//+------------------------------------------------------------------+
//| LiqScanner/Liquidity.mqh                                         |
//| ETAPA 1 - Identificacao de liquidez (EQH/EQL, topos/fundos       |
//|           expressivos)                                           |
//| ETAPA 2 - Captura de liquidez (pavio x fechamento)               |
//|                                                                  |
//| Topo/fundo VALIDO (padrao "N" do operador, p423 da apostila):    |
//|   perna impulsiva -> retracao -> retomada que quebra a estrutura |
//|   (fecha alem do extremo da perna 1). O extremo da retracao vira |
//|   liquidez nesse momento e fica ativo ate ser capturado.         |
//|                                                                  |
//| O motor percorre as velas FECHADAS em ordem cronologica, como se |
//| estivesse ao vivo. Cada decisao usa apenas velas ja fechadas,    |
//| entao nada que foi marcado muda depois (sem repintura).          |
//|                                                                  |
//| O lado dos fundos e processado com precos negados (-low,-close), |
//| assim a mesma logica serve para os dois lados.                   |
//+------------------------------------------------------------------+
#ifndef LIQSCANNER_LIQUIDITY_MQH
#define LIQSCANNER_LIQUIDITY_MQH

#include "Types.mqh"
#include "Swings.mqh"
#include "Structure.mqh"

class CLiquidityEngine
  {
public:
   //--- parametros
   ENUM_LIQ_SWING_MODE SwingMode;       // qualidade (p489) ou fractal
   int               SwingLeft;         // barras a esquerda do swing simples
   int               SwingRight;        // barras a direita (= atraso de confirmacao)
   int               MajorLeft;         // idem para topo/fundo expressivo
   int               MajorRight;
   ENUM_LIQ_TOL_MODE TolMode;
   double            TolPoints;         // tolerancia em pontos (modo pontos)
   double            TolAtrMult;        // tolerancia = ATR * mult (modo ATR)
   int               AtrPeriod;
   int               MinBarsBetween;    // distancia minima entre toques
   int               MaxBarsBetween;    // distancia maxima entre toques
   int               MaxAgeBars;        // nivel sem toque ha mais que isso expira
   int               MinTouches;        // toques para virar EQH/EQL (>=2)
   double            SweepBufferPoints; // quanto alem do nivel conta como captura
   double            PointSize;
   bool              ValidEnabled;      // marcar topos/fundos validos (padrao "N")
   bool              ValidOnlyBos;      // so os nascidos de BOS (a favor da tendencia)
   int               ValidMaxAgeBars;   // 0 = vale ate ser capturado

   //--- resultados
   SLiqLevel         Levels[];
   int               LevelCount;
   SLiqEvent         Events[];
   int               EventCount;

                     CLiquidityEngine(void);
   void              Run(const MqlRates &r[], const int n, const CStructureEngine &sc);
   bool              IsPool(const int k) const { return(Levels[k].touches >= MinTouches); }
   bool              IsDrawable(const int k) const { return(Levels[k].touches >= MinTouches || Levels[k].major || Levels[k].valid); }

private:
   double            Tolerance(const double atr) const;
   void              RunSide(const bool isHigh, const MqlRates &r[], const double &h[],
                             const double &c[], const double &atr[], const int n,
                             const int &conf[]);
   int               NewLevel(const bool isHigh, const int s, const double price,
                              const double tol, const MqlRates &r[]);
   void              PushEvent(const datetime t, const ENUM_LIQ_EVENT type, const int k,
                               const double priceT, const double sgn);
   void              RunValid(const MqlRates &r[], const int n, const CStructureEngine &sc);
   void              SortEvents(void);
  };

//+------------------------------------------------------------------+
CLiquidityEngine::CLiquidityEngine(void)
  {
   SwingMode = LIQ_SWING_QUALITY;
   SwingLeft = 3;
   SwingRight = 3;
   MajorLeft = 20;
   MajorRight = 8;
   TolMode = LIQ_TOL_ATR;
   TolPoints = 80;
   TolAtrMult = 0.10;
   AtrPeriod = 14;
   MinBarsBetween = 3;
   MaxBarsBetween = 150;
   MaxAgeBars = 600;
   MinTouches = 2;
   SweepBufferPoints = 0;
   PointSize = _Point;
   ValidEnabled = true;
   ValidOnlyBos = false;
   ValidMaxAgeBars = 0;
   LevelCount = 0;
   EventCount = 0;
  }

//+------------------------------------------------------------------+
double CLiquidityEngine::Tolerance(const double atr) const
  {
   double tol = (TolMode == LIQ_TOL_POINTS) ? TolPoints * PointSize : atr * TolAtrMult;
   return(MathMax(tol, PointSize));
  }

//+------------------------------------------------------------------+
//| r[] cronologico (0 = mais antiga), somente velas fechadas.       |
//+------------------------------------------------------------------+
void CLiquidityEngine::Run(const MqlRates &r[], const int n, const CStructureEngine &sc)
  {
   LevelCount = 0;
   EventCount = 0;
   ArrayResize(Levels, 0, 512);
   ArrayResize(Events, 0, 512);
   if(n < 10)
      return;

   double atr[];
   LiqComputeATR(r, n, AtrPeriod, atr);

   double hh[], hc[], lh[], lc[];
   ArrayResize(hh, n);
   ArrayResize(hc, n);
   ArrayResize(lh, n);
   ArrayResize(lc, n);
   for(int i = 0; i < n; i++)
     {
      hh[i] = r[i].high;
      hc[i] = r[i].close;
      lh[i] = -r[i].low;    // espelho: fundo vira "topo"
      lc[i] = -r[i].close;
     }
   RunSide(true,  r, hh, hc, atr, n, sc.ConfH);
   RunSide(false, r, lh, lc, atr, n, sc.ConfL);
   if(ValidEnabled)
      RunValid(r, n, sc);
   SortEvents();
  }

//+------------------------------------------------------------------+
int CLiquidityEngine::NewLevel(const bool isHigh, const int s, const double price,
                               const double tol, const MqlRates &r[])
  {
   int k = LevelCount++;
   ArrayResize(Levels, LevelCount, 512);
   Levels[k].isHigh     = isHigh;
   Levels[k].extreme    = price;
   Levels[k].inner      = price;
   Levels[k].peak       = price;
   Levels[k].tol        = tol;
   Levels[k].touches    = 1;
   Levels[k].major      = false;
   Levels[k].valid      = false;
   Levels[k].validChoch = false;
   Levels[k].firstIdx   = s;
   Levels[k].lastIdx    = s;
   Levels[k].formedIdx  = -1;
   Levels[k].endIdx     = -1;
   Levels[k].state      = LIQ_ACTIVE;
   Levels[k].sweepPrice = 0.0;
   Levels[k].firstTime  = r[s].time;
   Levels[k].lastTime   = r[s].time;
   Levels[k].formedTime = 0;
   Levels[k].endTime    = 0;
   return(k);
  }

//+------------------------------------------------------------------+
//| priceT esta no espaco transformado; sgn converte para real.      |
//+------------------------------------------------------------------+
void CLiquidityEngine::PushEvent(const datetime t, const ENUM_LIQ_EVENT type, const int k,
                                 const double priceT, const double sgn)
  {
   int i = EventCount++;
   ArrayResize(Events, EventCount, 512);
   Events[i].time     = t;
   Events[i].type     = type;
   Events[i].levelIdx = k;
   Events[i].isHigh   = Levels[k].isHigh;
   Events[i].price    = sgn * priceT;
   Events[i].level    = sgn * Levels[k].extreme;
   Events[i].touches  = Levels[k].touches;
   Events[i].major    = Levels[k].major;
   Events[i].valid    = Levels[k].valid;
  }

//+------------------------------------------------------------------+
void CLiquidityEngine::RunSide(const bool isHigh, const MqlRates &r[], const double &h[],
                               const double &c[], const double &atr[], const int n,
                               const int &conf[])
  {
   double sgn = isHigh ? 1.0 : -1.0;
   double buf = SweepBufferPoints * PointSize;
   int firstLevel = LevelCount;

   int levelOfBar[];               // swing da barra i pertence a qual nivel
   ArrayResize(levelOfBar, n);
   ArrayInitialize(levelOfBar, -1);

   int active[];                   // indices de niveis ativos
   int nActive = 0;
   ArrayResize(active, 0, 256);

   for(int t = 0; t < n; t++)
     {
      //=== 1) A vela t captura/invalida algum nivel ativo? ===========
      for(int a = nActive - 1; a >= 0; a--)
        {
         int k = active[a];
         bool pool = (Levels[k].touches >= MinTouches) || Levels[k].major;
         bool remove = false;

         if(t - Levels[k].lastIdx > MaxAgeBars)
           {
            Levels[k].state  = LIQ_EXPIRED;
            Levels[k].endIdx = t;
            remove = true;
           }
         else
           {
            // Pool/expressivo: qualquer violacao alem do buffer = captura.
            // Swing simples: ainda pode virar topo nivelado se a violacao
            // ficar dentro da tolerancia.
            double thr = pool ? Levels[k].extreme + buf : Levels[k].extreme + Levels[k].tol;
            if(h[t] > thr)
              {
               if(pool)
                 {
                  bool broken = (c[t] > Levels[k].extreme);
                  Levels[k].state      = broken ? LIQ_BROKEN : LIQ_SWEPT;
                  Levels[k].sweepPrice = h[t];
                  PushEvent(r[t].time, broken ? LIQ_EV_BROKEN : LIQ_EV_SWEPT, k, h[t], sgn);
                 }
               else
                  Levels[k].state = LIQ_INVALID;
               Levels[k].endIdx = t;
               remove = true;
              }
            else
               if(h[t] > Levels[k].peak)
                  Levels[k].peak = h[t];
           }

         if(remove)
           {
            active[a] = active[nActive - 1];
            nActive--;
            ArrayResize(active, nActive, 256);
           }
        }

      //=== 2) Novo swing simples confirmado nesta vela ===============
      int s = -1;
      if(SwingMode == LIQ_SWING_FRACTAL)
        {
         int sf = t - SwingRight;
         if(sf >= SwingLeft && LiqIsPivot(h, n, sf, SwingLeft, SwingRight))
            s = sf;
        }
      else
         if(t < ArraySize(conf))
            s = conf[t];          // topo/fundo pela regra do retrocesso (Structure.mqh)
      if(s >= 0)
        {
         double price = h[s];
         double tol   = Tolerance(atr[s]);
         int    best  = -1;
         double bestD = DBL_MAX;

         for(int a = 0; a < nActive; a++)
           {
            int k = active[a];
            int gap = s - Levels[k].lastIdx;
            if(gap < MinBarsBetween || gap > MaxBarsBetween)
               continue;
            double ext = MathMax(MathMax(Levels[k].extreme, price), Levels[k].peak);
            double inn = MathMin(Levels[k].inner, price);
            if(ext - inn > Levels[k].tol)
               continue;
            double d = MathAbs(price - Levels[k].extreme);
            if(d < bestD)
              {
               bestD = d;
               best  = k;
              }
           }

         if(best >= 0)
           {
            int k = best;
            Levels[k].extreme  = MathMax(MathMax(Levels[k].extreme, price), Levels[k].peak);
            Levels[k].inner    = MathMin(Levels[k].inner, price);
            Levels[k].peak     = Levels[k].extreme;
            Levels[k].touches++;
            Levels[k].lastIdx  = s;
            Levels[k].lastTime = r[s].time;
            levelOfBar[s] = k;
            if(Levels[k].touches == MinTouches)
              {
               if(Levels[k].formedIdx < 0)
                 {
                  Levels[k].formedIdx  = t;
                  Levels[k].formedTime = r[t].time;
                 }
               PushEvent(r[t].time, LIQ_EV_POOL_FORMED, k, Levels[k].extreme, sgn);
              }
           }
         else
           {
            int k = NewLevel(isHigh, s, price, tol, r);
            nActive++;
            ArrayResize(active, nActive, 256);
            active[nActive - 1] = k;
            levelOfBar[s] = k;
           }
        }

      //=== 3) Topo/fundo expressivo confirmado nesta vela ============
      int sm = t - MajorRight;
      if(sm >= MajorLeft && LiqIsPivot(h, n, sm, MajorLeft, MajorRight))
        {
         int k = levelOfBar[sm];
         if(k >= 0 && Levels[k].state == LIQ_ACTIVE && !Levels[k].major)
           {
            Levels[k].major = true;
            if(Levels[k].formedIdx < 0)
              {
               Levels[k].formedIdx  = t;
               Levels[k].formedTime = r[t].time;
              }
            PushEvent(r[t].time, LIQ_EV_MAJOR_FORMED, k, Levels[k].extreme, sgn);
           }
        }
     }

   //--- volta os precos do lado dos fundos para valores reais
   for(int k = firstLevel; k < LevelCount; k++)
     {
      if(!isHigh)
        {
         Levels[k].extreme    = -Levels[k].extreme;
         Levels[k].inner      = -Levels[k].inner;
         Levels[k].peak       = -Levels[k].peak;
         Levels[k].sweepPrice = -Levels[k].sweepPrice;
        }
      if(Levels[k].endIdx >= 0)
         Levels[k].endTime = r[Levels[k].endIdx].time;
     }
  }

//+------------------------------------------------------------------+
//| Topos/fundos validos. Cada quebra de estrutura (Structure.mqh)   |
//| traz o extremo da retracao que ficou antes dela (originIdx):     |
//|   quebra para baixo -> topo valido (liquidez acima)              |
//|   quebra para cima  -> fundo valido (liquidez abaixo)            |
//| O nivel nasce no fechamento da vela da quebra (sem repintura) e  |
//| fica ativo ate ser capturado (pavio ou fechamento alem).         |
//+------------------------------------------------------------------+
void CLiquidityEngine::RunValid(const MqlRates &r[], const int n, const CStructureEngine &sc)
  {
   double buf = SweepBufferPoints * PointSize;
   int first = LevelCount;
   for(int b = 0; b < sc.BreakCount; b++)
     {
      if(ValidOnlyBos && sc.Breaks[b].choch)
         continue;
      int t   = sc.Breaks[b].idx;
      int o   = sc.Breaks[b].originIdx;
      int lv  = sc.Breaks[b].levelIdx;
      if(o <= lv || o >= t || t >= n)
         continue;                          // sem retracao entre a perna 1 e a quebra
      bool   isHigh = (sc.Breaks[b].dir < 0);
      double price  = isHigh ? r[o].high : r[o].low;

      bool dup = false;                     // mesma vela ja marcada
      for(int k = first; k < LevelCount && !dup; k++)
         dup = (Levels[k].isHigh == isHigh && Levels[k].firstIdx == o);
      if(dup)
         continue;

      int k = NewLevel(isHigh, o, price, 0.0, r);
      Levels[k].valid      = true;
      Levels[k].validChoch = sc.Breaks[b].choch;
      Levels[k].formedIdx  = t;
      Levels[k].formedTime = r[t].time;
      PushEvent(r[t].time, LIQ_EV_VALID_FORMED, k, price, 1.0);

      for(int j = t + 1; j < n; j++)
        {
         if(ValidMaxAgeBars > 0 && j - t > ValidMaxAgeBars)
           {
            Levels[k].state = LIQ_EXPIRED;
            Levels[k].endIdx = j;
            break;
           }
         bool hit = isHigh ? (r[j].high > price + buf) : (r[j].low < price - buf);
         if(!hit)
            continue;
         bool broken = isHigh ? (r[j].close > price) : (r[j].close < price);
         Levels[k].state      = broken ? LIQ_BROKEN : LIQ_SWEPT;
         Levels[k].sweepPrice = isHigh ? r[j].high : r[j].low;
         Levels[k].endIdx     = j;
         PushEvent(r[j].time, broken ? LIQ_EV_BROKEN : LIQ_EV_SWEPT, k, Levels[k].sweepPrice, 1.0);
         break;
        }
      if(Levels[k].endIdx >= 0)
         Levels[k].endTime = r[Levels[k].endIdx].time;
     }
  }

//+------------------------------------------------------------------+
void CLiquidityEngine::SortEvents(void)
  {
   for(int i = 1; i < EventCount; i++)
     {
      SLiqEvent tmp = Events[i];
      int j = i - 1;
      // mesmo horario: topo/fundo valido primeiro (tem prioridade no setup)
      while(j >= 0 && (Events[j].time > tmp.time ||
                       (Events[j].time == tmp.time && tmp.valid && !Events[j].valid)))
        {
         Events[j + 1] = Events[j];
         j--;
        }
      Events[j + 1] = tmp;
     }
  }

#endif
//+------------------------------------------------------------------+
