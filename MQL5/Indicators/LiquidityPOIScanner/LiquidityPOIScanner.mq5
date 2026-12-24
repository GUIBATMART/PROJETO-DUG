//+------------------------------------------------------------------+
//| LiquidityPOIScanner.mq5                                          |
//| Scanner de Liquidez e POI - XAUUSD                               |
//|                                                                  |
//| Versao 0.4 - Etapas 1 a 5 (Modelo #1 da apostila)                |
//|   Etapa 1: liquidez (topo/fundo valido "N", EQH/EQL,       - M15 |
//|            topos/fundos expressivos)                             |
//|   Etapa 2: captura de liquidez (pavio x fechamento)      - M15   |
//|   Etapa 3: CHoCH + BOS por fechamento (Q1/Q2)            - M5    |
//|   Etapa 4: POI = bloco de origem, em premium/discount    - M5    |
//|   Etapa 5: retorno ao POI -> X amarelo + alerta          - M1    |
//|                                                                  |
//| Indicador de analise: NAO abre ordens.                           |
//| Usa somente velas fechadas -> sinais nao repintam.               |
//+------------------------------------------------------------------+
#property copyright   "Projeto Scanner de Liquidez e POI"
#property version     "0.50"
#property description "Liquidez -> captura -> CHoCH + BOS -> POI -> retorno ao POI (X amarelo)."
#property description "Etapas 1-5. Sem execucao automatica."
#property indicator_chart_window
#property indicator_buffers 0
#property indicator_plots   0

#include "LiqScanner/Types.mqh"
#include "LiqScanner/Swings.mqh"
#include "LiqScanner/Structure.mqh"
#include "LiqScanner/Liquidity.mqh"
#include "LiqScanner/Setups.mqh"
#include "LiqScanner/Draw.mqh"
#include "LiqScanner/Alerts.mqh"

//============================== INPUTS ==============================
input group "=== Timeframes ==="
input ENUM_TIMEFRAMES     InpTF               = PERIOD_M15;   // Contexto / liquidez
input ENUM_TIMEFRAMES     InpSetupTF          = PERIOD_M5;    // Estrutura e POI
input ENUM_TIMEFRAMES     InpEntryTF          = PERIOD_M1;    // Retorno ao POI (entrada)
input int                 InpLookback         = 2000;         // Velas analisadas no contexto
input int                 InpLookbackSetup    = 4000;         // Velas analisadas no TF de setup

input group "=== Swings ==="
input ENUM_LIQ_SWING_MODE InpSwingMode        = LIQ_SWING_QUALITY; // Topos/fundos: retrocesso de qualidade ou fractal
input int                 InpSwingLeft        = 3;            // Fractal: velas a esquerda
input int                 InpSwingRight       = 3;            // Fractal: velas a direita
input int                 InpMajorLeft        = 20;           // Topo/fundo expressivo: velas a esquerda
input int                 InpMajorRight       = 8;            // Topo/fundo expressivo: velas a direita

input group "=== Topo/Fundo valido (padrao N) ==="
input bool                InpValidEnabled     = true;         // Marcar topo/fundo valido (perna 3 quebrou a estrutura)
input bool                InpValidOnlyBos     = false;        // So a favor da tendencia (ignorar os de CHoCH)
input int                 InpValidMaxAge      = 0;            // Expira apos N velas (0 = ate ser capturado)
input bool                InpOnlyValidSetups  = false;        // Setups so apos captura de topo/fundo valido

input group "=== Topos/Fundos nivelados ==="
input ENUM_LIQ_TOL_MODE   InpTolMode          = LIQ_TOL_ATR;  // Tolerancia: pontos fixos ou fracao do ATR
input double              InpTolPoints        = 80;           // Tolerancia em pontos (modo pontos)
input double              InpTolAtrMult       = 0.10;         // Tolerancia = ATR x este valor (modo ATR)
input int                 InpAtrPeriod        = 14;           // Periodo do ATR
input int                 InpMinBarsBetween   = 3;            // Distancia minima entre toques (velas)
input int                 InpMaxBarsBetween   = 150;          // Distancia maxima entre toques (velas)
input int                 InpMinTouches       = 2;            // Toques minimos para EQH/EQL
input int                 InpMaxAgeBars       = 600;          // Expira nivel sem toque ha N velas

input group "=== Captura de liquidez ==="
input double              InpSweepBufferPts   = 0;            // Ultrapassar o nivel em mais de N pontos
input double              InpExpressiveAtr    = 0.25;         // Captura expressiva: profundidade >= ATR x

input group "=== Modelo de POI ==="
input ENUM_POI_MODEL      InpPoiModel         = POI_MODEL_CHOCH_BOS; // CHoCH + BOS (apostila) ou estrutura 1-2-3 (Cleverson)
input ENUM_TIMEFRAMES     InpTF123            = PERIOD_M1;    // 1-2-3: tempo grafico do padrao (M1, M2 ou M5)
input int                 InpMax123Bars       = 120;          // 1-2-3: max. velas da captura ate a quebra do 3

input group "=== CHoCH + BOS e POI ==="
input bool                InpRequireChoch     = true;         // 1a quebra apos a captura precisa ser CHoCH
input int                 InpMaxBarsToChoch   = 36;           // Max. velas (TF setup) captura -> CHoCH
input int                 InpMaxBarsToBos     = 48;           // Max. velas (TF setup) CHoCH -> BOS
input ENUM_POI_SOURCE     InpPoiSource        = POI_FROM_BOS; // Qual impulso define o POI
input ENUM_OB_MODE        InpObMode           = OB_LAST_CANDLE; // Bloco: ultima vela contraria ou grupo
input int                 InpObLookback       = 3;            // Velas para tras procurando a vela contraria
input bool                InpRequirePremium   = true;         // POI acima (venda) / abaixo (compra) dos 50%
input int                 InpPoiExpiryMin     = 360;          // POI expira apos N minutos sem retorno

input group "=== Visual ==="
input bool                InpShowValid        = true;         // Mostrar topos/fundos validos
input bool                InpShowEqual        = true;         // Mostrar EQH/EQL
input bool                InpShowMajor        = true;         // Mostrar topos/fundos expressivos
input bool                InpShowHistory      = true;         // Mostrar niveis ja capturados/expirados
input bool                InpShowZone         = true;         // Mostrar zona entre os toques
input bool                InpShowLabels       = true;         // Mostrar textos
input bool                InpShowSetups       = true;         // Mostrar POIs / CHoCH / BOS
input bool                InpShowEndedSetups  = true;         // Mostrar POIs invalidados/expirados
input int                 InpMaxSetupsDraw    = 30;           // Quantos setups recentes desenhar
input color               InpColHigh          = clrOrangeRed; // Liquidez acima (topos)
input color               InpColLow           = clrDodgerBlue;// Liquidez abaixo (fundos)
input color               InpColEnded         = clrDarkGray;  // Niveis/POIs encerrados
input color               InpColSweep         = clrMagenta;   // Marcador de captura
input color               InpColPoiSell       = C'120,40,40'; // POI de venda
input color               InpColPoiBuy        = C'30,90,50';  // POI de compra
input color               InpColStructure     = clrSilver;    // Linhas de CHoCH/BOS
input color               InpColX             = clrYellow;    // X de retorno ao POI
input int                 InpWidth            = 1;            // Espessura EQH/EQL
input int                 InpWidthMajor       = 2;            // Espessura expressivos
input int                 InpFontSize         = 7;            // Tamanho do texto
input bool                InpShowPanel        = true;         // Painel resumo

input group "=== Alertas ==="
input bool                InpAlertTouch       = true;         // Alertar retorno ao POI (X amarelo)
input bool                InpAlertArmed       = false;        // Alertar POI armado (CHoCH+BOS)
input bool                InpAlertValid       = true;         // Alertar topo/fundo valido formado
input bool                InpAlertValidSweep  = true;         // Alertar captura de topo/fundo valido
input bool                InpAlertSweep       = false;        // Alertar captura das outras liquidezes
input bool                InpAlertPool        = false;        // Alertar EQH/EQL formado
input int                 InpMinScoreAlert    = -9;           // Nota minima para alertar setups
input bool                InpPopup            = true;         // Janela de alerta do MT5
input bool                InpPush             = false;        // Notificacao no celular (push)
input bool                InpSound            = false;        // Som
input string              InpSoundFile        = "alert.wav";  // Arquivo de som
input bool                InpQueue            = false;        // Enviar para Discord/Telegram/e-mail (precisa do EA LiqScannerAvisos)
input string              InpQueueFile        = "LiqScanner_avisos.txt"; // Fila de avisos (MQL5/Files)

input group "=== Exportacao / testes ==="
input bool                InpExportCSV        = false;        // Gravar eventos e setups em CSV (MQL5/Files)
input string              InpPrefix           = "LPS_";       // Prefixo dos objetos

//============================== ESTADO ==============================
CLiquidityEngine g_liq;
CStructureEngine g_strC;   // estrutura do contexto (tendencia + swings da liquidez)
CStructureEngine g_strS;   // estrutura do TF de setup
CStructureEngine g_strP;   // estrutura do TF do padrao 1-2-3
CSetupEngine     g_setups;
SLiqDrawStyle    g_style;
SSetupDrawStyle  g_sstyle;
SLiqNotify       g_notify;
ENUM_TIMEFRAMES  g_tfC, g_tfS, g_tfE, g_tfP;
datetime         g_lastScanBar = 0;
datetime         g_watermark   = 0;     // alertas so para eventos conhecidos apos isso
bool             g_alertArmed  = false;

//+------------------------------------------------------------------+
ENUM_TIMEFRAMES ResolveTF(const ENUM_TIMEFRAMES tf)
  {
   return((tf == PERIOD_CURRENT) ? (ENUM_TIMEFRAMES)_Period : tf);
  }

//+------------------------------------------------------------------+
int OnInit()
  {
   g_tfC = ResolveTF(InpTF);
   g_tfS = ResolveTF(InpSetupTF);
   g_tfE = ResolveTF(InpEntryTF);
   g_tfP = ResolveTF(InpTF123);
   if(PeriodSeconds(g_tfP) < PeriodSeconds(g_tfE))
      g_tfP = g_tfE;                       // o padrao nao pode ser menor que o TF de entrada
   if(PeriodSeconds(g_tfS) > PeriodSeconds(g_tfC) || PeriodSeconds(g_tfE) > PeriodSeconds(g_tfS))
      Print("Aviso: use timeframes decrescentes (contexto >= setup >= entrada).");

   //--- liquidez
   g_liq.SwingMode         = InpSwingMode;
   g_liq.SwingLeft         = MathMax(1, InpSwingLeft);
   g_liq.SwingRight        = MathMax(1, InpSwingRight);
   g_liq.MajorLeft         = MathMax(g_liq.SwingLeft,  InpMajorLeft);
   g_liq.MajorRight        = MathMax(g_liq.SwingRight, InpMajorRight);
   g_liq.TolMode           = InpTolMode;
   g_liq.TolPoints         = MathMax(0.0, InpTolPoints);
   g_liq.TolAtrMult        = MathMax(0.0, InpTolAtrMult);
   g_liq.AtrPeriod         = MathMax(1, InpAtrPeriod);
   g_liq.MinBarsBetween    = MathMax(1, InpMinBarsBetween);
   g_liq.MaxBarsBetween    = MathMax(g_liq.MinBarsBetween, InpMaxBarsBetween);
   g_liq.MinTouches        = MathMax(2, InpMinTouches);
   g_liq.MaxAgeBars        = MathMax(10, InpMaxAgeBars);
   g_liq.SweepBufferPoints = MathMax(0.0, InpSweepBufferPts);
   g_liq.PointSize         = _Point;
   g_liq.ValidEnabled      = InpValidEnabled;
   g_liq.ValidOnlyBos      = InpValidOnlyBos;
   g_liq.ValidMaxAgeBars   = MathMax(0, InpValidMaxAge);

   //--- setups
   g_setups.RequireChoch      = InpRequireChoch;
   g_setups.PoiSource         = InpPoiSource;
   g_setups.ObMode            = InpObMode;
   g_setups.ObLookback        = MathMax(0, InpObLookback);
   g_setups.MaxBarsCapToChoch = MathMax(1, InpMaxBarsToChoch);
   g_setups.MaxBarsChochToBos = MathMax(1, InpMaxBarsToBos);
   g_setups.ExpiryMinutes     = MathMax(1, InpPoiExpiryMin);
   g_setups.ExpressiveAtr     = MathMax(0.0, InpExpressiveAtr);
   g_setups.RequirePremium    = InpRequirePremium;
   g_setups.OnlyValid         = InpOnlyValidSetups;
   g_setups.Max123Bars        = MathMax(10, InpMax123Bars);

   //--- visual
   g_style.showEqual   = InpShowEqual;
   g_style.showMajor   = InpShowMajor;
   g_style.showValid   = InpShowValid;
   g_style.showHistory = InpShowHistory;
   g_style.showZone    = InpShowZone;
   g_style.showLabels  = InpShowLabels;
   g_style.colHigh     = InpColHigh;
   g_style.colLow      = InpColLow;
   g_style.colEnded    = InpColEnded;
   g_style.colSweep    = InpColSweep;
   g_style.width       = InpWidth;
   g_style.widthMajor  = InpWidthMajor;
   g_style.fontSize    = InpFontSize;

   g_sstyle.show          = InpShowSetups;
   g_sstyle.showStructure = true;
   g_sstyle.showEnded     = InpShowEndedSetups;
   g_sstyle.maxSetups     = MathMax(1, InpMaxSetupsDraw);
   g_sstyle.colBuy        = InpColPoiBuy;
   g_sstyle.colSell       = InpColPoiSell;
   g_sstyle.colEnded      = InpColEnded;
   g_sstyle.colStructure  = InpColStructure;
   g_sstyle.colX          = InpColX;
   g_sstyle.fontSize      = InpFontSize;

   //--- alertas
   g_notify.popup     = InpPopup;
   g_notify.push      = InpPush;
   g_notify.sound     = InpSound;
   g_notify.log       = true;
   g_notify.soundFile = InpSoundFile;
   g_notify.queue     = InpQueue;
   g_notify.queueFile = InpQueueFile;

   IndicatorSetString(INDICATOR_SHORTNAME, "LiquidityPOIScanner (" + LiqTfName(g_tfC) + "/" +
                      LiqTfName(g_tfS) + "/" + LiqTfName(g_tfE) + ")");
   EventSetTimer(5);
   return(INIT_SUCCEEDED);
  }

//+------------------------------------------------------------------+
void OnDeinit(const int reason)
  {
   EventKillTimer();
   ObjectsDeleteAll(0, InpPrefix);
   Comment("");
  }

//+------------------------------------------------------------------+
int OnCalculate(const int rates_total,
                const int prev_calculated,
                const datetime &time[],
                const double &open[],
                const double &high[],
                const double &low[],
                const double &close[],
                const long &tick_volume[],
                const long &volume[],
                const int &spread[])
  {
   CheckNewBar();
   return(rates_total);
  }

//+------------------------------------------------------------------+
void OnTimer()
  {
   CheckNewBar();
  }

//+------------------------------------------------------------------+
//| Recalcula quando fecha uma vela nova no TF de entrada (o menor). |
//+------------------------------------------------------------------+
void CheckNewBar()
  {
   datetime lastClosed = iTime(_Symbol, g_tfE, 1);
   if(lastClosed <= 0)
      return;
   if(lastClosed == g_lastScanBar)
      return;
   if(Scan())
      g_lastScanBar = lastClosed;
  }

//+------------------------------------------------------------------+
bool Scan()
  {
   int secC = PeriodSeconds(g_tfC);
   int secS = PeriodSeconds(g_tfS);
   int secE = PeriodSeconds(g_tfE);

   //--- somente velas fechadas (a partir da posicao 1)
   MqlRates rc[], rs[], re[];
   ArraySetAsSeries(rc, false);
   ArraySetAsSeries(rs, false);
   ArraySetAsSeries(re, false);
   int nc = CopyRates(_Symbol, g_tfC, 1, InpLookback, rc);
   int ns = CopyRates(_Symbol, g_tfS, 1, InpLookbackSetup, rs);
   if(nc < 100 || ns < 100)
      return(false);
   int wantE = (int)MathMin(60000.0, (double)InpLookbackSetup * secS / MathMax(secE, 1));
   int ne = CopyRates(_Symbol, g_tfE, 1, MathMax(wantE, 100), re);
   if(ne < 100)
      return(false);

   //--- Etapas 1-2 (contexto)
   g_strC.Run(rc, nc);
   g_liq.Run(rc, nc, g_strC);

   //--- Etapas 3-5 (setup + entrada)
   if(InpPoiModel == POI_MODEL_123)
     {
      int secP = PeriodSeconds(g_tfP);
      MqlRates rp[];
      ArraySetAsSeries(rp, false);
      int wantP = (int)MathMin(60000.0, (double)InpLookbackSetup * secS / MathMax(secP, 1));
      int np = CopyRates(_Symbol, g_tfP, 1, MathMax(wantP, 100), rp);
      if(np < 100)
         return(false);
      g_strP.Run(rp, np);
      g_setups.Run123(rc, nc, secC, g_liq, g_strC, rp, np, secP, g_strP, re, ne, secE);
     }
   else
     {
      g_strS.Run(rs, ns);
      g_setups.Run(rc, nc, secC, g_liq, g_strC, rs, ns, secS, g_strS, re, ne, secE);
     }

   //--- desenho
   datetime nowT = re[ne - 1].time + secE;
   LiqDrawLevels(InpPrefix, g_liq, g_style, nowT);
   LiqDrawSetups(InpPrefix, g_setups, g_sstyle, nowT);

   //--- alertas: so eventos que ficaram conhecidos desde a ultima varredura
   if(g_alertArmed)
      FireAlerts(secC, nowT);
   g_watermark  = nowT;
   g_alertArmed = true;

   if(InpShowPanel)
      DrawPanel();
   if(InpExportCSV)
      ExportCSV();

   ChartRedraw();
   return(true);
  }

//+------------------------------------------------------------------+
bool IsNew(const datetime known, const datetime nowT)
  {
   return(known > g_watermark && known <= nowT);
  }

//+------------------------------------------------------------------+
void FireAlerts(const int secC, const datetime nowT)
  {
   //--- eventos de liquidez (conhecidos no fechamento da vela de contexto)
   for(int i = 0; i < g_liq.EventCount; i++)
     {
      ENUM_LIQ_EVENT t = g_liq.Events[i].type;
      bool sweep = (t == LIQ_EV_SWEPT || t == LIQ_EV_BROKEN);
      bool vld   = g_liq.Events[i].valid;
      bool want = (sweep && vld && InpAlertValidSweep) ||
                  (sweep && !vld && InpAlertSweep) ||
                  (t == LIQ_EV_VALID_FORMED && InpAlertValid) ||
                  (t == LIQ_EV_POOL_FORMED && InpAlertPool);
      if(want && IsNew(g_liq.Events[i].time + secC, nowT))
         LiqNotify(g_notify, LiqEventText(g_liq.Events[i], _Symbol, g_tfC));
     }

   //--- setups
   for(int i = 0; i < g_setups.SetupCount; i++)
     {
      if(g_setups.Setups[i].score < InpMinScoreAlert)
         continue;
      if(InpAlertArmed && IsNew(g_setups.Setups[i].armedTime, nowT))
         LiqNotify(g_notify, LiqSetupText(g_setups.Setups[i], _Symbol, false));
      if(InpAlertTouch && g_setups.Setups[i].state == SETUP_TOUCHED &&
         IsNew(g_setups.Setups[i].endTime, nowT))
         LiqNotify(g_notify, LiqSetupText(g_setups.Setups[i], _Symbol, true));
     }
  }

//+------------------------------------------------------------------+
void DrawPanel()
  {
   int eqh = 0, eql = 0, mh = 0, ml = 0, vh = 0, vl = 0;
   for(int k = 0; k < g_liq.LevelCount; k++)
     {
      if(g_liq.Levels[k].state != LIQ_ACTIVE)
         continue;
      bool hi = g_liq.Levels[k].isHigh;
      if(g_liq.Levels[k].valid)
        {
         if(hi) vh++;
         else   vl++;
        }
      else
      if(g_liq.IsPool(k))
        {
         if(hi) eqh++;
         else   eql++;
        }
      else
         if(g_liq.Levels[k].major)
           {
            if(hi) mh++;
            else   ml++;
           }
     }

   string tr = "indefinida";
   int nT = ArraySize(g_strC.Trend);
   if(nT > 0)
      tr = (g_strC.Trend[nT - 1] > 0) ? "ALTA" : ((g_strC.Trend[nT - 1] < 0) ? "BAIXA" : "indefinida");

   string txt = "Scanner de Liquidez e POI v0.5 (" + (InpPoiModel == POI_MODEL_123 ? "1-2-3 " + LiqTfName(g_tfP) : "CHoCH+BOS") + ")  [" + _Symbol + " " + LiqTfName(g_tfC) + "/" +
                LiqTfName(g_tfS) + "/" + LiqTfName(g_tfE) + "]\n";
   txt += "Tendencia " + LiqTfName(g_tfC) + ": " + tr + "\n";
   txt += "Topos validos (acima): " + IntegerToString(vh) + " | Fundos validos (abaixo): " + IntegerToString(vl) + "\n";
   txt += "Liquidez acima:  EQH " + IntegerToString(eqh) + " | expressivos " + IntegerToString(mh) + "\n";
   txt += "Liquidez abaixo: EQL " + IntegerToString(eql) + " | expressivos " + IntegerToString(ml) + "\n";

   int armed = 0;
   for(int i = 0; i < g_setups.SetupCount; i++)
      if(g_setups.Setups[i].state == SETUP_ARMED)
         armed++;
   txt += "POIs aguardando retorno: " + IntegerToString(armed) + "\n";

   int shown = 0;
   for(int i = g_setups.SetupCount - 1; i >= 0 && shown < 4; i--, shown++)
     {
      string st = "aguardando";
      switch(g_setups.Setups[i].state)
        {
         case SETUP_TOUCHED: st = "X retorno"; break;
         case SETUP_INVALID: st = "invalidado"; break;
         case SETUP_EXPIRED: st = "expirado"; break;
         default: break;
        }
      if(shown == 0)
         txt += "Ultimos setups:\n";
      txt += "  " + TimeToString(g_setups.Setups[i].bosTime, TIME_DATE | TIME_MINUTES) + "  " +
             (g_setups.Setups[i].dir < 0 ? "VENDA " : "COMPRA") + "  nota " +
             LiqGrade(g_setups.Setups[i].score) + " (" + IntegerToString(g_setups.Setups[i].score) +
             ")  " + st + "\n";
     }
   Comment(txt);
  }

//+------------------------------------------------------------------+
void ExportCSV()
  {
   string fn = "LiqScanner_" + _Symbol + "_" + LiqTfName(g_tfC) + ".csv";
   int h = FileOpen(fn, FILE_WRITE | FILE_CSV | FILE_ANSI, ';');
   if(h != INVALID_HANDLE)
     {
      FileWrite(h, "time", "event", "side", "level", "price", "touches", "major", "valid");
      for(int i = 0; i < g_liq.EventCount; i++)
         FileWrite(h,
                   TimeToString(g_liq.Events[i].time, TIME_DATE | TIME_MINUTES),
                   EnumToString(g_liq.Events[i].type),
                   g_liq.Events[i].isHigh ? "HIGH" : "LOW",
                   DoubleToString(g_liq.Events[i].level, _Digits),
                   DoubleToString(g_liq.Events[i].price, _Digits),
                   IntegerToString(g_liq.Events[i].touches),
                   g_liq.Events[i].major ? "1" : "0",
                   g_liq.Events[i].valid ? "1" : "0");
      FileClose(h);
     }

   fn = "LiqScanner_" + _Symbol + "_setups.csv";
   h = FileOpen(fn, FILE_WRITE | FILE_CSV | FILE_ANSI, ';');
   if(h != INVALID_HANDLE)
     {
      FileWrite(h, "capture", "side", "liq_level", "liq_valid", "sweep_extreme", "choch_time", "choch_q",
                "bos_time", "bos_q", "poi_low", "poi_high", "fvg", "trend_ctx", "score", "grade",
                "state", "touch_time");
      for(int i = 0; i < g_setups.SetupCount; i++)
        {
         SSetup s = g_setups.Setups[i];
         FileWrite(h,
                   TimeToString(s.captureTime, TIME_DATE | TIME_MINUTES),
                   s.dir < 0 ? "SELL" : "BUY",
                   DoubleToString(s.liqLevel, _Digits),
                   s.liqValid ? "1" : "0",
                   DoubleToString(s.sweepExtreme, _Digits),
                   TimeToString(s.chochTime, TIME_DATE | TIME_MINUTES),
                   IntegerToString(s.chochTier),
                   TimeToString(s.bosTime, TIME_DATE | TIME_MINUTES),
                   IntegerToString(s.bosTier),
                   DoubleToString(MathMin(s.proximal, s.distal), _Digits),
                   DoubleToString(MathMax(s.proximal, s.distal), _Digits),
                   s.fvg ? "1" : "0",
                   IntegerToString(s.trendCtx),
                   IntegerToString(s.score),
                   LiqGrade(s.score),
                   EnumToString(s.state),
                   s.touchTime > 0 ? TimeToString(s.touchTime, TIME_DATE | TIME_MINUTES) : "");
        }
      FileClose(h);
     }
  }
//+------------------------------------------------------------------+
