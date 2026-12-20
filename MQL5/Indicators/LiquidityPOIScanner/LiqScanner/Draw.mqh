//+------------------------------------------------------------------+
//| LiqScanner/Draw.mqh                                              |
//| Desenho das regioes de liquidez e das capturas no grafico.       |
//+------------------------------------------------------------------+
#ifndef LIQSCANNER_DRAW_MQH
#define LIQSCANNER_DRAW_MQH

#include "Types.mqh"
#include "Liquidity.mqh"
#include "Setups.mqh"

struct SLiqDrawStyle
  {
   bool   showEqual;     // EQH/EQL
   bool   showMajor;     // topos/fundos expressivos
   bool   showValid;     // topos/fundos validos (padrao "N")
   bool   showHistory;   // niveis ja capturados/expirados
   bool   showZone;      // retangulo entre o toque mais interno e o mais externo
   bool   showLabels;
   color  colHigh;
   color  colLow;
   color  colEnded;
   color  colSweep;
   int    width;
   int    widthMajor;
   int    fontSize;
  };

//+------------------------------------------------------------------+
void LiqObjCommon(const string nm, const color col, const bool back)
  {
   ObjectSetInteger(0, nm, OBJPROP_COLOR, col);
   ObjectSetInteger(0, nm, OBJPROP_BACK, back);
   ObjectSetInteger(0, nm, OBJPROP_SELECTABLE, false);
   ObjectSetInteger(0, nm, OBJPROP_SELECTED, false);
   ObjectSetInteger(0, nm, OBJPROP_HIDDEN, true);
  }

//+------------------------------------------------------------------+
string LiqLevelLabel(const CLiquidityEngine &eng, const int k)
  {
   string txt;
   bool high = eng.Levels[k].isHigh;
   if(eng.Levels[k].valid)
      txt = high ? "Topo de liquidez (valido)" : "Fundo de liquidez (valido)";
   else
   if(eng.IsPool(k))
     {
      txt = (high ? "EQH x" : "EQL x") + IntegerToString(eng.Levels[k].touches);
      if(eng.Levels[k].major)
         txt += (high ? " + topo expressivo" : " + fundo expressivo");
     }
   else
      txt = high ? "Topo expressivo" : "Fundo expressivo";

   if(eng.Levels[k].state == LIQ_SWEPT)
      txt += " | capturada (pavio)";
   else
      if(eng.Levels[k].state == LIQ_BROKEN)
         txt += " | capturada (fechamento)";
      else
         if(eng.Levels[k].state == LIQ_EXPIRED)
            txt += " | expirada";
   return(txt);
  }

//+------------------------------------------------------------------+
//| Redesenha tudo. lastTime = horario usado como fim visual.        |
//+------------------------------------------------------------------+
void LiqDrawLevels(const string prefix, const CLiquidityEngine &eng,
                   const SLiqDrawStyle &st, const datetime lastTime)
  {
   ObjectsDeleteAll(0, prefix);

   for(int k = 0; k < eng.LevelCount; k++)
     {
      if(!eng.IsDrawable(k))
         continue;
      bool pool  = eng.IsPool(k);
      bool major = eng.Levels[k].major;
      bool valid = eng.Levels[k].valid;
      if(!((pool && st.showEqual) || (major && st.showMajor) || (valid && st.showValid)))
         continue;

      ENUM_LIQ_STATE state = eng.Levels[k].state;
      if(state == LIQ_INVALID)
         continue;
      bool active = (state == LIQ_ACTIVE);
      if(!active && !st.showHistory)
         continue;

      bool     high = eng.Levels[k].isHigh;
      double   p    = eng.Levels[k].extreme;
      datetime t1   = eng.Levels[k].firstTime;
      datetime t2   = active ? lastTime : eng.Levels[k].endTime;
      color    col  = active ? (high ? st.colHigh : st.colLow) : st.colEnded;
      string   id   = IntegerToString(k);

      //--- linha do nivel
      string ln = prefix + "lv_" + id;
      if(ObjectCreate(0, ln, OBJ_TREND, 0, t1, p, t2, p))
        {
         LiqObjCommon(ln, col, true);
         ObjectSetInteger(0, ln, OBJPROP_RAY_RIGHT, active);
         ObjectSetInteger(0, ln, OBJPROP_STYLE, active ? STYLE_SOLID : STYLE_DOT);
         ObjectSetInteger(0, ln, OBJPROP_WIDTH, (major || valid) ? st.widthMajor : st.width);
         ObjectSetString(0, ln, OBJPROP_TOOLTIP, LiqLevelLabel(eng, k));
        }

      //--- zona entre os toques
      double inner = eng.Levels[k].inner;
      if(st.showZone && pool && MathAbs(p - inner) > _Point)
        {
         string zn = prefix + "zn_" + id;
         if(ObjectCreate(0, zn, OBJ_RECTANGLE, 0, t1, p, t2, inner))
           {
            LiqObjCommon(zn, col, true);
            ObjectSetInteger(0, zn, OBJPROP_FILL, true);
           }
        }

      //--- texto
      if(st.showLabels)
        {
         string tx = prefix + "tx_" + id;
         if(ObjectCreate(0, tx, OBJ_TEXT, 0, t1, p))
           {
            LiqObjCommon(tx, col, false);
            ObjectSetString(0, tx, OBJPROP_TEXT, LiqLevelLabel(eng, k));
            ObjectSetString(0, tx, OBJPROP_FONT, "Arial");
            ObjectSetInteger(0, tx, OBJPROP_FONTSIZE, st.fontSize);
            ObjectSetInteger(0, tx, OBJPROP_ANCHOR, high ? ANCHOR_LEFT_LOWER : ANCHOR_LEFT_UPPER);
           }
        }

      //--- marcador da captura (Etapa 2)
      if(state == LIQ_SWEPT || state == LIQ_BROKEN)
        {
         string sw = prefix + "sw_" + id;
         if(ObjectCreate(0, sw, OBJ_ARROW, 0, eng.Levels[k].endTime, eng.Levels[k].sweepPrice))
           {
            LiqObjCommon(sw, st.colSweep, false);
            ObjectSetInteger(0, sw, OBJPROP_ARROWCODE, high ? 234 : 233);
            ObjectSetInteger(0, sw, OBJPROP_ANCHOR, high ? ANCHOR_BOTTOM : ANCHOR_TOP);
            ObjectSetInteger(0, sw, OBJPROP_WIDTH, 1);
            ObjectSetString(0, sw, OBJPROP_TOOLTIP,
                            (state == LIQ_SWEPT ? "Captura (pavio) " : "Captura (fechamento) ")
                            + DoubleToString(eng.Levels[k].sweepPrice, _Digits));
           }
        }
     }
  }


//====================================================================
//  SETUPS (Etapas 3-5)
//====================================================================
struct SSetupDrawStyle
  {
   bool   show;
   bool   showStructure;  // linhas de CHoCH/BOS
   bool   showEnded;      // POIs invalidados/expirados
   int    maxSetups;      // quantos setups recentes desenhar
   color  colBuy;
   color  colSell;
   color  colEnded;
   color  colStructure;
   color  colX;
   int    fontSize;
  };

void LiqDrawBreakLine(const string nm, const datetime t1, const datetime t2, const double p,
                      const string label, const color col, const int fontSize, const bool above)
  {
   if(ObjectCreate(0, nm, OBJ_TREND, 0, t1, p, t2, p))
     {
      LiqObjCommon(nm, col, true);
      ObjectSetInteger(0, nm, OBJPROP_RAY_RIGHT, false);
      ObjectSetInteger(0, nm, OBJPROP_STYLE, STYLE_DOT);
      ObjectSetInteger(0, nm, OBJPROP_WIDTH, 1);
     }
   string tx = nm + "_t";
   if(ObjectCreate(0, tx, OBJ_TEXT, 0, t1 + (t2 - t1) / 2, p))
     {
      LiqObjCommon(tx, col, false);
      ObjectSetString(0, tx, OBJPROP_TEXT, label);
      ObjectSetString(0, tx, OBJPROP_FONT, "Arial");
      ObjectSetInteger(0, tx, OBJPROP_FONTSIZE, fontSize);
      ObjectSetInteger(0, tx, OBJPROP_ANCHOR, above ? ANCHOR_LOWER : ANCHOR_UPPER);
     }
  }

void LiqDrawSetups(const string prefix, const CSetupEngine &se, const SSetupDrawStyle &st,
                   const datetime nowTime)
  {
   if(!st.show)
      return;
   int start = MathMax(0, se.SetupCount - st.maxSetups);
   for(int i = start; i < se.SetupCount; i++)
     {
      ENUM_SETUP_STATE state = se.Setups[i].state;
      bool ended = (state == SETUP_INVALID || state == SETUP_EXPIRED);
      if(ended && !st.showEnded)
         continue;

      bool   sell = (se.Setups[i].dir < 0);
      string id   = prefix + "su_" + IntegerToString(i) + "_";
      color  col  = ended ? st.colEnded : (sell ? st.colSell : st.colBuy);

      //--- 1-2-3: linhas da captura do 2 e da quebra do 3 + numeros
      if(st.showStructure && se.Setups[i].model == POI_MODEL_123)
        {
         LiqDrawBreakLine(id + "ch", se.Setups[i].chochLevelTime, se.Setups[i].chochTime,
                          se.Setups[i].chochLevel, "captura do 2", st.colStructure, st.fontSize, sell);
         LiqDrawBreakLine(id + "bo", se.Setups[i].bosLevelTime, se.Setups[i].bosTime,
                          se.Setups[i].bosLevel, "quebra do 3", st.colStructure, st.fontSize, !sell);
         datetime pt[3];
         double   pp[3];
         pt[0] = se.Setups[i].p1Time; pp[0] = se.Setups[i].p1;
         pt[1] = se.Setups[i].p2Time; pp[1] = se.Setups[i].p2;
         pt[2] = se.Setups[i].p3Time; pp[2] = se.Setups[i].p3;
         for(int k = 0; k < 3; k++)
           {
            string nn = id + "n" + IntegerToString(k + 1);
            if(ObjectCreate(0, nn, OBJ_TEXT, 0, pt[k], pp[k]))
              {
               bool topo = ((k != 1) == !sell);         // compra: 1 e 3 sao topos
               LiqObjCommon(nn, clrRoyalBlue, false);
               ObjectSetString(0, nn, OBJPROP_TEXT, IntegerToString(k + 1));
               ObjectSetString(0, nn, OBJPROP_FONT, "Arial Bold");
               ObjectSetInteger(0, nn, OBJPROP_FONTSIZE, st.fontSize + 2);
               ObjectSetInteger(0, nn, OBJPROP_ANCHOR, topo ? ANCHOR_LOWER : ANCHOR_UPPER);
              }
           }
        }
      else
      //--- CHoCH e BOS
      if(st.showStructure)
        {
         LiqDrawBreakLine(id + "ch", se.Setups[i].chochLevelTime, se.Setups[i].chochTime,
                          se.Setups[i].chochLevel, "CHoCH" + (se.Setups[i].chochTier == 1 ? "" : " (corpo)"),
                          st.colStructure, st.fontSize, !sell);
         LiqDrawBreakLine(id + "bo", se.Setups[i].bosLevelTime, se.Setups[i].bosTime,
                          se.Setups[i].bosLevel, "BOS" + (se.Setups[i].bosTier == 1 ? "" : " (corpo)"),
                          st.colStructure, st.fontSize, !sell);
        }

      //--- POI
      datetime t2 = (state == SETUP_ARMED) ? nowTime : se.Setups[i].endTime;
      string rc = id + "poi";
      if(ObjectCreate(0, rc, OBJ_RECTANGLE, 0, se.Setups[i].obTime, se.Setups[i].distal,
                      t2, se.Setups[i].proximal))
        {
         LiqObjCommon(rc, col, true);
         ObjectSetInteger(0, rc, OBJPROP_FILL, true);
         ObjectSetString(0, rc, OBJPROP_TOOLTIP,
                         (sell ? "POI VENDA " : "POI COMPRA ") + LiqGrade(se.Setups[i].score) +
                         " (" + IntegerToString(se.Setups[i].score) + ")");
        }
      string lb = id + "lb";
      if(ObjectCreate(0, lb, OBJ_TEXT, 0, se.Setups[i].obTime, se.Setups[i].distal))
        {
         string txt = (sell ? "POI VENDA " : "POI COMPRA ") + LiqGrade(se.Setups[i].score) +
                      " (" + IntegerToString(se.Setups[i].score) + ")";
         if(state == SETUP_INVALID)
            txt += " | invalidado";
         else
            if(state == SETUP_EXPIRED)
               txt += " | expirado";
         LiqObjCommon(lb, col, false);
         ObjectSetString(0, lb, OBJPROP_TEXT, txt);
         ObjectSetString(0, lb, OBJPROP_FONT, "Arial");
         ObjectSetInteger(0, lb, OBJPROP_FONTSIZE, st.fontSize);
         ObjectSetInteger(0, lb, OBJPROP_ANCHOR, sell ? ANCHOR_LEFT_LOWER : ANCHOR_LEFT_UPPER);
        }

      //--- X amarelo no toque (Etapa 5)
      if(state == SETUP_TOUCHED)
        {
         string xn = id + "x";
         if(ObjectCreate(0, xn, OBJ_TEXT, 0, se.Setups[i].touchTime, se.Setups[i].proximal))
           {
            LiqObjCommon(xn, st.colX, false);
            ObjectSetString(0, xn, OBJPROP_TEXT, "X");
            ObjectSetString(0, xn, OBJPROP_FONT, "Arial Black");
            ObjectSetInteger(0, xn, OBJPROP_FONTSIZE, 14);
            ObjectSetInteger(0, xn, OBJPROP_ANCHOR, ANCHOR_CENTER);
            ObjectSetString(0, xn, OBJPROP_TOOLTIP, "Retorno ao POI " +
                            DoubleToString(se.Setups[i].proximal, _Digits));
           }
        }
     }
  }

#endif
//+------------------------------------------------------------------+
