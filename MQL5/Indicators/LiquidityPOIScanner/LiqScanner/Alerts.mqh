//+------------------------------------------------------------------+
//| LiqScanner/Alerts.mqh                                            |
//| Notificacoes. Ponto unico de saida.                              |
//| Etapa 6: indicador nao pode usar WebRequest, entao cada alerta   |
//| vai para um arquivo de fila (MQL5/Files) que o EA                |
//| LiqScannerAvisos le e manda para o Discord e/ou o Telegram.      |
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
   bool   queue;      // gravar na fila do EA LiqScannerAvisos (Discord/Telegram)
   string queueFile;  // nome do arquivo em MQL5/Files
  };

//--- acrescenta uma linha na fila de avisos (uma linha por alerta)
void LiqQueueAppend(const string file, const string msg)
  {
   int h = FileOpen(file, FILE_READ | FILE_WRITE | FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_TXT | FILE_ANSI);
   if(h == INVALID_HANDLE)
     {
      Print("LiqScanner: nao consegui abrir a fila de avisos ", file, " (erro ", GetLastError(), ")");
      return;
     }
   FileSeek(h, 0, SEEK_END);
   string linha = msg;
   StringReplace(linha, "\r", " ");
   StringReplace(linha, "\n", " ");
   FileWriteString(h, linha + "\r\n");
   FileClose(h);
  }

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
   if(cfg.queue)
      LiqQueueAppend(cfg.queueFile, msg);   // Etapa 6: o EA LiqScannerAvisos envia
  }


//--- texto do alerta de setup (Etapa 5)
string LiqSetupText(const SSetup &su, const string sym, const bool touched)
  {
   bool sell = (su.dir < 0);
   string txt = sym + " | " + (sell ? "VENDA" : "COMPRA") + " | ";
   txt += touched ? "RETORNO AO POI" : (su.model == POI_MODEL_123 ? "POI armado (1-2-3)" : "POI armado (CHoCH+BOS)");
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
