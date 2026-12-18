//+------------------------------------------------------------------+
//| LiqScanner/Setups.mqh                                            |
//| ETAPAS 4 e 5 - POI e retorno ao POI (Modelo #1 da apostila)      |
//|                                                                  |
//| Sequencia exigida para cada captura de liquidez (TF contexto):   |
//|  1. Captura de liquidez (Etapa 2, M15)                           |
//|  2. CHoCH contra a captura (M5), quebra Q1/Q2 por fechamento     |
//|  3. BOS de confirmacao na mesma direcao (p434), sem o preco      |
//|     voltar alem do extremo da captura e sem quebra contraria     |
//|  4. POI = bloco de origem do impulso (ultima vela contraria,     |
//|     p391), em premium/discount (50% da impulsao, p701/p712)      |
//|  5. Retorno: primeiro TOQUE no bloco (M1) -> X amarelo + alerta  |
//|                                                                  |
//| Nota (pontuacao) - confluencias da apostila:                     |
//|   +1 captura a favor da tendencia do contexto (p459)             |
//|   -1 captura contra a tendencia (nota menor)                     |
//|   +1 captura expressiva (profundidade >= X ATR, p709)            |
//|   +1 liquidez com 3+ toques (p644/p706)                          |
//|   +1 CHoCH Q1   +1 BOS Q1   (p424)                               |
//|   +1 ineficiencia (FVG) no impulso que saiu do POI (p409/p697)   |
//+------------------------------------------------------------------+
#ifndef LIQSCANNER_SETUPS_MQH
#define LIQSCANNER_SETUPS_MQH

#include "Types.mqh"
#include "Swings.mqh"
#include "Liquidity.mqh"
#include "Structure.mqh"

//--- primeiro indice com time >= t (n se nenhum)
int LiqFindIdx(const MqlRates &r[], const int n, const datetime t)
  {
   int lo = 0, hi = n;
   while(lo < hi)
     {
      int mid = (lo + hi) / 2;
      if(r[mid].time < t)
         lo = mid + 1;
      else
         hi = mid;
     }
   return(lo);
  }

string LiqGrade(const int score)
  {
   if(score >= 5)
      return("A+");
   if(score >= 3)
      return("A");
   return("B");
  }

class CSetupEngine
  {
public:
   //--- parametros
   bool              RequireChoch;       // 1a quebra apos a captura precisa ser CHoCH
   ENUM_POI_SOURCE   PoiSource;
   ENUM_OB_MODE      ObMode;
   int               ObLookback;         // velas para tras procurando a vela contraria
   int               MaxBarsCapToChoch;  // (TF setup) captura -> CHoCH
   int               MaxBarsChochToBos;  // (TF setup) CHoCH -> BOS
   int               ExpiryMinutes;      // POI armado sem retorno -> expira
   double            ExpressiveAtr;      // profundidade minima da captura expressiva (x ATR contexto)
   bool              RequirePremium;     // POI precisa estar acima/abaixo dos 50% da impulsao
   bool              OnlyValid;          // so setups apos captura de topo/fundo valido

   SSetup            Setups[];
   int               SetupCount;

                     CSetupEngine(void);
   void              Run(const MqlRates &rc[], const int nc, const int secC,
                         const CLiquidityEngine &liq, const CStructureEngine &sc,
                         const MqlRates &rs[], const int ns, const int secS,
                         const CStructureEngine &ss,
                         const MqlRates &re[], const int ne, const int secE);
  };

//+------------------------------------------------------------------+
CSetupEngine::CSetupEngine(void)
  {
   RequireChoch      = true;
   PoiSource         = POI_FROM_BOS;
   ObMode            = OB_LAST_CANDLE;
   ObLookback        = 3;
   MaxBarsCapToChoch = 36;
   MaxBarsChochToBos = 48;
   ExpiryMinutes     = 360;
   ExpressiveAtr     = 0.25;
   RequirePremium    = true;
   OnlyValid         = false;
   SetupCount        = 0;
  }

//+------------------------------------------------------------------+
//| rc/sc = contexto (M15), rs/ss = setup (M5), re = entrada (M1)    |
//+------------------------------------------------------------------+
void CSetupEngine::Run(const MqlRates &rc[], const int nc, const int secC,
                       const CLiquidityEngine &liq, const CStructureEngine &sc,
                       const MqlRates &rs[], const int ns, const int secS,
                       const CStructureEngine &ss,
                       const MqlRates &re[], const int ne, const int secE)
  {
   SetupCount = 0;
   ArrayResize(Setups, 0, 64);
   if(nc < 20 || ns < 20)
      return;

   double atrC[];
   LiqComputeATR(rc, nc, 14, atrC);

   int used[];                        // CHoCH ja usado por outro setup
   ArrayResize(used, MathMax(ss.BreakCount, 1));
   ArrayInitialize(used, 0);

   for(int ev = 0; ev < liq.EventCount; ev++)
     {
      ENUM_LIQ_EVENT et = liq.Events[ev].type;
      if(et != LIQ_EV_SWEPT && et != LIQ_EV_BROKEN)
         continue;
      if(OnlyValid && !liq.Events[ev].valid)
         continue;

      int      dir = liq.Events[ev].isHigh ? -1 : +1;   // pegou topos -> venda
      datetime tc  = liq.Events[ev].time;
      if(tc < rs[0].time)
         continue;                                     // fora da janela do TF de setup
      int i5 = LiqFindIdx(rs, ns, tc);
      if(i5 >= ns)
         continue;

      //--- 1) primeira quebra na direcao do setup apos a captura
      int bi = -1;
      for(int b = 0; b < ss.BreakCount; b++)
        {
         if(ss.Breaks[b].idx < i5)
            continue;
         if(ss.Breaks[b].idx - i5 > MaxBarsCapToChoch)
            break;
         if(ss.Breaks[b].dir == dir)
           {
            bi = b;
            break;
           }
        }
      if(bi < 0)
         continue;
      if(RequireChoch && !ss.Breaks[bi].choch)
         continue;
      if(used[bi] != 0)
         continue;
      int c5 = ss.Breaks[bi].idx;

      //--- extremo da captura (do inicio da vela de captura ate o CHoCH)
      double ext = (dir < 0) ? -DBL_MAX : DBL_MAX;
      for(int k = i5; k <= c5; k++)
         ext = (dir < 0) ? MathMax(ext, rs[k].high) : MathMin(ext, rs[k].low);

      //--- 2) BOS de confirmacao
      int  bb = -1;
      bool bad = false;
      for(int b = bi + 1; b < ss.BreakCount; b++)
        {
         if(ss.Breaks[b].idx - c5 > MaxBarsChochToBos)
            break;
         if(ss.Breaks[b].dir != dir)
           {
            bad = true;                                // estrutura virou de novo
            break;
           }
         bb = b;
         break;
        }
      if(bad || bb < 0)
         continue;
      int b5 = ss.Breaks[bb].idx;
      for(int k = c5 + 1; k <= b5 && !bad; k++)
         if((dir < 0 && rs[k].high > ext) || (dir > 0 && rs[k].low < ext))
            bad = true;                                // passou do extremo da captura
      if(bad)
         continue;
      used[bi] = 1;

      //--- 3) POI: bloco de origem do impulso
      int origin = (PoiSource == POI_FROM_BOS) ? ss.Breaks[bb].originIdx : ss.Breaks[bi].originIdx;
      int legEnd = (PoiSource == POI_FROM_BOS) ? b5 : c5;

      int obLast = -1;
      for(int k = origin; k >= MathMax(0, origin - ObLookback); k--)
        {
         bool opp = (dir < 0) ? (rs[k].close > rs[k].open) : (rs[k].close < rs[k].open);
         if(opp)
           {
            obLast = k;
            break;
           }
        }
      if(obLast < 0)
         obLast = origin;
      int obFirst = obLast;
      if(ObMode == OB_CANDLE_GROUP)
         while(obFirst - 1 >= 0 && obLast - obFirst < 5 &&
               ((dir < 0) ? (rs[obFirst - 1].close > rs[obFirst - 1].open)
                          : (rs[obFirst - 1].close < rs[obFirst - 1].open)))
            obFirst--;

      double zHi = -DBL_MAX, zLo = DBL_MAX;
      for(int k = obFirst; k <= obLast; k++)
        {
         zHi = MathMax(zHi, rs[k].high);
         zLo = MathMin(zLo, rs[k].low);
        }
      if(dir < 0)
         zHi = MathMax(zHi, rs[origin].high);         // inclui o extremo da origem
      else
         zLo = MathMin(zLo, rs[origin].low);
      double proximal = (dir < 0) ? zLo : zHi;
      double distal   = (dir < 0) ? zHi : zLo;

      //--- premium / discount: 50% da impulsao que saiu do POI
      double legFar = (dir < 0) ? DBL_MAX : -DBL_MAX;
      for(int k = origin; k <= legEnd; k++)
         legFar = (dir < 0) ? MathMin(legFar, rs[k].low) : MathMax(legFar, rs[k].high);
      double legStart = (dir < 0) ? rs[origin].high : rs[origin].low;
      double mid      = (legStart + legFar) / 2.0;
      double zMid     = (proximal + distal) / 2.0;
      bool   located  = (dir < 0) ? (zMid >= mid) : (zMid <= mid);
      if(RequirePremium && !located)
         continue;

      //--- ineficiencia (FVG) no impulso
      bool fvg = false;
      for(int k = origin + 1; k < legEnd && k + 1 < ns; k++)
        {
         if((dir < 0 && rs[k + 1].high < rs[k - 1].low) ||
            (dir > 0 && rs[k + 1].low > rs[k - 1].high))
           {
            fvg = true;
            break;
           }
        }

      //--- nota
      int ic = LiqFindIdx(rc, nc, tc);
      if(ic >= nc)
         ic = nc - 1;
      int trendCtx = (ic > 0) ? sc.Trend[ic - 1] : 0;
      double depth = MathAbs(liq.Events[ev].price - liq.Events[ev].level);
      bool expressive = (depth >= ExpressiveAtr * atrC[ic]);
      int score = 0;
      if(trendCtx == dir)
         score++;
      else
         if(trendCtx == -dir)
            score--;
      if(expressive)
         score++;
      if(liq.Events[ev].touches >= 3)
         score++;
      if(liq.Events[ev].valid)
         score++;                                      // liquidez "top" do operador
      if(ss.Breaks[bi].tier == 1)
         score++;
      if(ss.Breaks[bb].tier == 1)
         score++;
      if(fvg)
         score++;

      //--- 4) retorno ao POI (TF de entrada, velas fechadas)
      datetime armed = rs[b5].time + secS;
      if(armed < tc + secC)
         armed = tc + secC;                            // captura so e conhecida no fechamento do M15
      datetime invT = 0;
      for(int b = bb + 1; b < ss.BreakCount; b++)
         if(ss.Breaks[b].dir != dir)
           {
            invT = ss.Breaks[b].time + secS;
            break;
           }
      datetime expT = armed + ExpiryMinutes * 60;

      ENUM_SETUP_STATE st = SETUP_ARMED;
      datetime endT = 0, touchT = 0;
      if(ne > 0)
        {
         for(int j = LiqFindIdx(re, ne, armed); j < ne; j++)
           {
            datetime tj = re[j].time;
            if(invT > 0 && tj >= invT)
              {
               st = SETUP_INVALID;
               endT = invT;
               break;
              }
            if(tj >= expT)
              {
               st = SETUP_EXPIRED;
               endT = expT;
               break;
              }
            bool touch = (dir < 0) ? (re[j].high >= proximal) : (re[j].low <= proximal);
            if(touch)
              {
               st = SETUP_TOUCHED;
               touchT = tj;
               endT = tj + secE;
               break;
              }
           }
        }

      //--- grava
      int i = SetupCount++;
      ArrayResize(Setups, SetupCount, 64);
      Setups[i].dir            = dir;
      Setups[i].captureTime    = tc;
      Setups[i].liqLevel       = liq.Events[ev].level;
      Setups[i].sweepExtreme   = ext;
      Setups[i].liqTouches     = liq.Events[ev].touches;
      Setups[i].liqMajor       = liq.Events[ev].major;
      Setups[i].liqValid       = liq.Events[ev].valid;
      Setups[i].expressive     = expressive;
      Setups[i].trendCtx       = trendCtx;
      Setups[i].chochTier      = ss.Breaks[bi].tier;
      Setups[i].chochLevel     = ss.Breaks[bi].level;
      Setups[i].chochLevelTime = rs[ss.Breaks[bi].levelIdx].time;
      Setups[i].chochTime      = ss.Breaks[bi].time;
      Setups[i].bosTier        = ss.Breaks[bb].tier;
      Setups[i].bosLevel       = ss.Breaks[bb].level;
      Setups[i].bosLevelTime   = rs[ss.Breaks[bb].levelIdx].time;
      Setups[i].bosTime        = ss.Breaks[bb].time;
      Setups[i].obTime         = rs[obFirst].time;
      Setups[i].proximal       = proximal;
      Setups[i].distal         = distal;
      Setups[i].fvg            = fvg;
      Setups[i].armedTime      = armed;
      Setups[i].state          = st;
      Setups[i].endTime        = endT;
      Setups[i].touchTime      = touchT;
      Setups[i].score          = score;
     }
  }

#endif
//+------------------------------------------------------------------+
