//+------------------------------------------------------------------+
//| LiqScanner/Alerts.mqh                                            |
//| Notificacoes. Ponto unico de saida: na Etapa 6 o Telegram entra  |
//| aqui (WebRequest) sem mexer no resto do codigo.                  |
//+------------------------------------------------------------------+
#ifndef LIQSCANNER_ALERTS_MQH
#define LIQSCANNER_ALERTS_MQH

#include "Types.mqh"
#include "Setups.mqh"

struct SLiqNotify
  {
   bool   popup;
   bool   push;       // notificacao no celular (MetaQuotes ID configurado no MT5)
   bool   sound;
   bool   log;
   string soundFile;
  };

string LiqTfName(const ENUM_TIMEFRAMES tf)
  {
   string s = EnumToString(tf);
   return(StringSubstr(s, 7)); // remove "PERIOD_"
  }

string LiqEventName(const SLiqEvent &e)
  {
   switch(e.type)
     {
      case LIQ_EV_POOL_FORMED:
         return(e.isHigh ? "EQH formado" : "EQL formado");
      case LIQ_EV_MAJOR_FORMED:
         return(e.isHigh ? "Topo expressivo" : "Fundo expressivo");
      case LIQ_EV_VALID_FORMED:
         return(e.isHigh ? "Topo de liquidez VALIDO formado" : "Fundo de liquidez VALIDO formado");
      case LIQ_EV_SWEPT:
         if(e.valid)
            return(e.isHigh ? "CAPTURA do topo valido (pavio)" : "CAPTURA do fundo valido (pavio)");
         return(e.isHigh ? "Captura de liquidez ACIMA (pavio)" : "Captura de liquidez ABAIXO (pavio)");
      case LIQ_EV_BROKEN:
         if(e.valid)
            return(e.isHigh ? "CAPTURA do topo valido (fechou acima)" : "CAPTURA do fundo valido (fechou abaixo)");
         return(e.isHigh ? "Captura de liquidez ACIMA (fechamento)" : "Captura de liquidez ABAIXO (fechamento)");
     }
   return("?");
  }

string LiqEventText(const SLiqEvent &e, const string sym, const ENUM_TIMEFRAMES tf)
  {
   string txt = sym + " " + LiqTfName(tf) + " | " + LiqEventName(e)
                + " | nivel " + DoubleToString(e.level, _Digits);
   if(e.type == LIQ_EV_SWEPT || e.type == LIQ_EV_BROKEN)
      txt += " | extremo " + DoubleToString(e.price, _Digits);
   if(e.touches >= 2)
      txt += " | toques " + IntegerToString(e.touches);
   return(txt);
  }

void LiqNotify(const SLiqNotify &cfg, const string msg)
  {
   if(cfg.log)
      Print(msg);
   if(cfg.popup)
      Alert(msg);
   if(cfg.push)
      SendNotification(msg);
   if(cfg.sound)
      PlaySound(cfg.soundFile);
   // Etapa 6: envio para Telegram aqui.
  }


//--- texto do alerta de setup (Etapa 5)
string LiqSetupText(const SSetup &su, const string sym, const bool touched)
  {
   bool sell = (su.dir < 0);
   string txt = sym + " | " + (sell ? "VENDA" : "COMPRA") + " | ";
   txt += touched ? "RETORNO AO POI" : "POI armado (CHoCH+BOS)";
   txt += " " + DoubleToString(MathMin(su.proximal, su.distal), _Digits) + "-" +
          DoubleToString(MathMax(su.proximal, su.distal), _Digits);
   txt += " | nota " + LiqGrade(su.score) + " (" + IntegerToString(su.score) + ")";
   txt += " | stop " + (sell ? "acima de " : "abaixo de ") + DoubleToString(su.sweepExtreme, _Digits);
   txt += " | liquidez " + (su.liqValid ? (sell ? "topo valido " : "fundo valido ") : "") +
          DoubleToString(su.liqLevel, _Digits);
   if(su.trendCtx == -su.dir)
      txt += " (contra tendencia)";
   return(txt);
  }

#endif
//+------------------------------------------------------------------+
