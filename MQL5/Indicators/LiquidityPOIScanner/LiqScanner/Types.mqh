//+------------------------------------------------------------------+
//| LiqScanner/Types.mqh                                             |
//| Tipos compartilhados por todos os modulos do scanner.            |
//+------------------------------------------------------------------+
#ifndef LIQSCANNER_TYPES_MQH
#define LIQSCANNER_TYPES_MQH

//--- Modo de tolerancia para considerar dois topos/fundos "nivelados"
enum ENUM_LIQ_TOL_MODE
  {
   LIQ_TOL_POINTS = 0, // Pontos fixos
   LIQ_TOL_ATR    = 1  // Fracao do ATR
  };

//--- Estado de uma regiao de liquidez
enum ENUM_LIQ_STATE
  {
   LIQ_ACTIVE  = 0, // Intacta (liquidez ainda no lugar)
   LIQ_SWEPT   = 1, // Capturada so com pavio (fechou de volta)
   LIQ_BROKEN  = 2, // Capturada com fechamento alem do nivel
   LIQ_EXPIRED = 3, // Ficou velha demais sem ser tocada
   LIQ_INVALID = 4  // Swing simples ultrapassado antes de virar pool (interno)
  };

//--- Eventos emitidos pelo motor (usados em alertas e no CSV)
enum ENUM_LIQ_EVENT
  {
   LIQ_EV_POOL_FORMED  = 0, // Topos/fundos nivelados confirmados
   LIQ_EV_MAJOR_FORMED = 1, // Topo/fundo expressivo confirmado
   LIQ_EV_SWEPT        = 2, // Captura de liquidez (pavio, fechou de volta)
   LIQ_EV_BROKEN       = 3, // Captura de liquidez (fechou alem)
   LIQ_EV_VALID_FORMED = 4  // Topo/fundo valido confirmado (perna 3 quebrou a estrutura)
  };

//--- Regiao de liquidez (todos os precos em valores reais apos Run())
struct SLiqLevel
  {
   bool           isHigh;     // true = liquidez acima (topos), false = abaixo (fundos)
   double         extreme;    // preco mais externo (onde estao os stops)
   double         inner;      // preco mais interno dos toques (zona = inner..extreme)
   double         peak;       // uso interno: maior excursao desde o ultimo toque
   double         tol;        // tolerancia usada (preco)
   int            touches;    // numero de toques (swings) no nivel
   bool           major;      // topo/fundo expressivo
   bool           valid;      // topo/fundo valido: extremo da retracao de um "N" (perna 3 quebrou a perna 1)
   bool           validChoch; // valido nascido de um CHoCH (e nao de um BOS a favor da tendencia)
   int            firstIdx;   // barra do primeiro toque
   int            lastIdx;    // barra do ultimo toque
   int            formedIdx;  // barra em que virou pool/expressivo (confirmacao)
   int            endIdx;     // barra da captura/expiracao (-1 se ativo)
   ENUM_LIQ_STATE state;
   double         sweepPrice; // extremo da vela que capturou
   datetime       firstTime;
   datetime       lastTime;
   datetime       formedTime;
   datetime       endTime;
  };

//--- Evento
struct SLiqEvent
  {
   datetime       time;       // abertura da vela (TF de analise) em que o evento fechou
   ENUM_LIQ_EVENT type;
   int            levelIdx;
   bool           isHigh;
   double         price;      // preco do evento (nivel ou extremo da captura)
   double         level;      // preco do nivel de liquidez
   int            touches;
   bool           major;
   bool           valid;      // evento de um topo/fundo valido
  };

//====================================================================
//  ESTRUTURA (Etapa 3)
//====================================================================

//--- Como os topos/fundos (swings) sao identificados
enum ENUM_LIQ_SWING_MODE
  {
   LIQ_SWING_QUALITY = 0, // Retrocesso de qualidade (apostila p489)
   LIQ_SWING_FRACTAL = 1  // Fractal de N velas
  };

//--- Topo/fundo confirmado
struct SStrSwing
  {
   int      idx;          // vela do extremo
   int      confirmIdx;   // vela que confirmou (perdeu a minima/maxima da vela do extremo)
   bool     isHigh;
   double   price;        // pavio
   double   body;         // corpo (maior/menor entre abertura e fechamento)
  };

//--- Quebra de estrutura (BOS ou CHoCH)
struct SStrBreak
  {
   int      idx;          // vela que fechou alem do nivel
   datetime time;
   int      dir;          // +1 quebra para cima, -1 para baixo
   bool     choch;        // true = CHoCH (contra a tendencia), false = BOS (a favor)
   int      tier;         // 1 = fechou alem do pavio, 2 = fechou alem do corpo (p413-415)
   int      levelIdx;     // vela do topo/fundo rompido
   double   level;        // pavio do topo/fundo rompido
   int      originIdx;    // inicio da perna que rompeu (topo/fundo valido deixado)
   double   originPrice;
  };

//====================================================================
//  SETUPS (Etapas 4 e 5)
//====================================================================

enum ENUM_POI_SOURCE
  {
   POI_FROM_BOS   = 0, // Bloco de origem do BOS (2o ponto de entrada, p435)
   POI_FROM_CHOCH = 1  // Bloco de origem do CHoCH (regiao da captura, p371)
  };

enum ENUM_OB_MODE
  {
   OB_LAST_CANDLE  = 0, // So a ultima vela contraria (p391)
   OB_CANDLE_GROUP = 1  // Grupo de velas contrarias seguidas
  };

//--- Como o POI e encontrado depois da captura
enum ENUM_POI_MODEL
  {
   POI_MODEL_CHOCH_BOS = 0, // CHoCH + BOS e ultima vela contraria (apostila)
   POI_MODEL_123       = 1  // Estrutura 1-2-3 (Cleverson): captura do 2, quebra do 3
  };

enum ENUM_SETUP_STATE
  {
   SETUP_ARMED   = 0, // POI valido, aguardando retorno
   SETUP_TOUCHED = 1, // Preco voltou ao POI (X amarelo)
   SETUP_INVALID = 2, // Estrutura contraria antes do retorno
   SETUP_EXPIRED = 3  // Tempo maximo sem retorno
  };

struct SSetup
  {
   int              dir;            // +1 compra, -1 venda
   int              model;          // ENUM_POI_MODEL
   //--- pontos 1, 2 e 3 (so no modelo 1-2-3)
   datetime         p1Time, p2Time, p3Time;
   double           p1, p2, p3;
   //--- liquidez/captura (TF de contexto)
   datetime         captureTime;
   double           liqLevel;
   double           sweepExtreme;   // extremo da captura (referencia de stop)
   int              liqTouches;
   bool             liqMajor;
   bool             liqValid;       // liquidez capturada era um topo/fundo valido
   bool             expressive;     // captura profunda (>= X ATR)
   int              trendCtx;       // tendencia do TF de contexto na captura (+1/-1/0)
   //--- estrutura (TF de setup)
   int              chochTier;
   double           chochLevel;
   datetime         chochLevelTime;
   datetime         chochTime;
   int              bosTier;
   double           bosLevel;
   datetime         bosLevelTime;
   datetime         bosTime;
   //--- POI
   datetime         obTime;
   double           proximal;       // borda de entrada (toque)
   double           distal;         // borda oposta
   bool             fvg;            // ineficiencia no impulso que saiu do POI
   datetime         armedTime;      // fechamento da vela do BOS
   //--- retorno
   ENUM_SETUP_STATE state;
   datetime         endTime;
   datetime         touchTime;
   //--- nota
   int              score;
  };

#endif
//+------------------------------------------------------------------+
