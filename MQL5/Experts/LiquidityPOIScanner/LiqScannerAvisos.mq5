//+------------------------------------------------------------------+
//| LiqScannerAvisos.mq5                                             |
//| Etapa 6 - envia os alertas do Scanner de Liquidez e POI para o   |
//| Discord (webhook) e/ou o Telegram (bot).                         |
//|                                                                  |
//| Por que um EA? No MT5 indicador nao pode usar WebRequest.        |
//| O indicador grava cada alerta numa fila (MQL5/Files) e este EA   |
//| le a fila e envia. Este EA NAO abre, fecha nem altera ordens.    |
//|                                                                  |
//| Antes de usar: Ferramentas -> Opcoes -> Expert Advisors ->       |
//| "Permitir WebRequest para as URLs listadas" e adicione:          |
//|   https://discord.com        (Discord)                           |
//|   https://api.telegram.org   (Telegram)                          |
//+------------------------------------------------------------------+
#property copyright   "Projeto Scanner de Liquidez e POI"
#property version     "0.10"
#property description "Envia os alertas do Scanner de Liquidez e POI para Discord e/ou Telegram."
#property description "Nao opera: nenhuma ordem e enviada."

input group "=== Discord ==="
input string InpDiscordWebhook = "";      // URL do webhook (Canal -> Editar -> Integracoes -> Webhooks)

input group "=== Telegram ==="
input string InpTelegramToken  = "";      // Token do bot (@BotFather)
input string InpTelegramChatId = "";      // ID do chat que recebe

input group "=== Fila ==="
input string InpQueueFile      = "LiqScanner_avisos.txt"; // Mesmo nome do input do indicador
input bool   InpSendTest       = true;    // Mandar uma mensagem de teste ao iniciar
input int    InpPollSeconds    = 2;       // Ler a fila a cada N segundos

long   g_pos = 0;          // ate onde a fila ja foi lida (bytes)
string g_qDiscord[];       // mensagens ainda nao enviadas ao Discord
string g_qTelegram[];      // mensagens ainda nao enviadas ao Telegram
int    g_triesDiscord = 0, g_triesTelegram = 0;   // tentativas seguidas que falharam

//+------------------------------------------------------------------+
string JsonEscape(const string s)
  {
   string r = s;
   StringReplace(r, "\\", "\\\\");
   StringReplace(r, "\"", "\\\"");
   StringReplace(r, "\r", " ");
   StringReplace(r, "\n", "\\n");
   StringReplace(r, "\t", " ");
   return(r);
  }

//--- POST com corpo JSON. Devolve o codigo HTTP (ou -1 em erro do MT5).
int PostJson(const string url, const string json)
  {
   char data[], result[];
   string resHeaders;
   int n = StringToCharArray(json, data, 0, WHOLE_ARRAY, CP_UTF8);
   if(n > 0)
      ArrayResize(data, n - 1);   // tira o \0 do final
   ResetLastError();
   int code = WebRequest("POST", url, "Content-Type: application/json\r\n", 10000, data, result, resHeaders);
   if(code == -1)
     {
      int err = GetLastError();
      if(err == 4014)
         Print("Avisos: URL nao liberada. Ferramentas -> Opcoes -> Expert Advisors -> permita WebRequest para ",
               StringFind(url, "discord") >= 0 ? "https://discord.com" : "https://api.telegram.org");
      else
         Print("Avisos: WebRequest falhou (erro ", err, ")");
     }
   else if(code >= 300)
      Print("Avisos: resposta ", code, " - ", CharArrayToString(result, 0, WHOLE_ARRAY, CP_UTF8));
   return(code);
  }

bool HasDiscord()  { return(StringLen(InpDiscordWebhook) > 0); }
bool HasTelegram() { return(StringLen(InpTelegramToken) > 0 && StringLen(InpTelegramChatId) > 0); }

bool SendDiscord(const string msg)
  {
   string txt = StringLen(msg) > 1900 ? StringSubstr(msg, 0, 1900) : msg;   // limite do Discord: 2000
   int c = PostJson(InpDiscordWebhook, "{\"content\":\"" + JsonEscape(txt) + "\"}");
   return(c >= 200 && c < 300);
  }

bool SendTelegram(const string msg)
  {
   string url = "https://api.telegram.org/bot" + InpTelegramToken + "/sendMessage";
   int c = PostJson(url, "{\"chat_id\":\"" + JsonEscape(InpTelegramChatId) + "\",\"text\":\"" + JsonEscape(msg) + "\"}");
   return(c >= 200 && c < 300);
  }

void Push(string &q[], const string msg)
  {
   int k = ArraySize(q);
   ArrayResize(q, k + 1);
   q[k] = msg;
  }

//--- envia o primeiro da fila de um destino; a falha so repete para esse destino
void Drain(string &q[], int &tries, const bool discord)
  {
   for(int sent = 0; sent < 2 && ArraySize(q) > 0; sent++)   // Discord limita ~5 a cada 2 s
     {
      bool ok = discord ? SendDiscord(q[0]) : SendTelegram(q[0]);
      if(!ok)
        {
         if(++tries >= 5)
           {
            Print("Avisos: desisti (", discord ? "Discord" : "Telegram", ") depois de 5 tentativas: ", q[0]);
            ArrayRemove(q, 0, 1);
            tries = 0;
           }
         return;                                   // tenta de novo na proxima rodada
        }
      tries = 0;
      ArrayRemove(q, 0, 1);
     }
  }

//--- le as linhas novas da fila
void ReadQueue()
  {
   int h = FileOpen(InpQueueFile, FILE_READ | FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_TXT | FILE_ANSI);
   if(h == INVALID_HANDLE)
      return;                                  // o indicador ainda nao gravou nada
   long size = (long)FileSize(h);
   if(size < g_pos)
      g_pos = 0;                               // a fila foi apagada/recriada
   if(size > g_pos)
     {
      FileSeek(h, g_pos, SEEK_SET);
      while(!FileIsEnding(h))
        {
         string line = FileReadString(h);
         StringTrimLeft(line);
         StringTrimRight(line);
         if(StringLen(line) == 0)
            continue;
         if(HasDiscord())
            Push(g_qDiscord, line);
         if(HasTelegram())
            Push(g_qTelegram, line);
        }
      g_pos = (long)FileTell(h);
     }
   FileClose(h);
  }

//+------------------------------------------------------------------+
int OnInit()
  {
   if(!HasDiscord() && !HasTelegram())
     {
      Alert("LiqScannerAvisos: preencha o webhook do Discord e/ou o token + chat ID do Telegram.");
      return(INIT_PARAMETERS_INCORRECT);
     }
   // comeca do fim da fila: nao reenvia alertas antigos
   int h = FileOpen(InpQueueFile, FILE_READ | FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_TXT | FILE_ANSI);
   if(h != INVALID_HANDLE)
     {
      g_pos = (long)FileSize(h);
      FileClose(h);
     }
   if(InpSendTest)
     {
      string teste = "Scanner de Liquidez e POI: avisos ligados (" + AccountInfoString(ACCOUNT_SERVER) + ")";
      if(HasDiscord())
         Print("Avisos: teste no Discord ", SendDiscord(teste) ? "OK" : "FALHOU (veja a mensagem acima)");
      if(HasTelegram())
         Print("Avisos: teste no Telegram ", SendTelegram(teste) ? "OK" : "FALHOU (veja a mensagem acima)");
     }
   EventSetTimer(MathMax(1, InpPollSeconds));
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason)
  {
   EventKillTimer();
  }

void OnTimer()
  {
   ReadQueue();
   if(HasDiscord())
      Drain(g_qDiscord, g_triesDiscord, true);
   if(HasTelegram())
      Drain(g_qTelegram, g_triesTelegram, false);
  }

void OnTick()
  {
  }
//+------------------------------------------------------------------+
