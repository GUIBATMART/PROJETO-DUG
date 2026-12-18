//+------------------------------------------------------------------+
//| LiqScanner/Structure.mqh                                         |
//| ETAPA 3 - Estrutura de mercado: topos/fundos, BOS e CHoCH        |
//|                                                                  |
//| Regras da apostila:                                              |
//|  - Retrocesso de qualidade (p489): um topo so e confirmado       |
//|    quando uma vela perde a MINIMA da vela que fez a maxima       |
//|    (espelhado para fundos).                                      |
//|  - Topo/fundo valido (p423): o fundo deixado antes do BOS de     |
//|    alta e a protecao; perde-lo = CHoCH de baixa (e vice-versa).  |
//|  - Qualidade da quebra (p413-415):                               |
//|      Q1 = fechamento alem do pavio                               |
//|      Q2 = fechamento alem do corpo, sem passar o pavio           |
//|      so pavio = NAO e quebra (pode ser captura, p482)            |
//|                                                                  |
//| Percorre as velas fechadas em ordem: nada usa o futuro.          |
//+------------------------------------------------------------------+
#ifndef LIQSCANNER_STRUCTURE_MQH
#define LIQSCANNER_STRUCTURE_MQH

#include "Types.mqh"

class CStructureEngine
  {
public:
   SStrSwing         Swings[];
   int               SwingCount;
   SStrBreak         Breaks[];
   int               BreakCount;
   int               Trend[];   // tendencia apos a vela t: +1 alta, -1 baixa, 0 indefinida
   int               ConfH[];   // indice do topo confirmado na vela t, ou -1
   int               ConfL[];   // indice do fundo confirmado na vela t, ou -1

                     CStructureEngine(void) { SwingCount = 0; BreakCount = 0; }
   void              Run(const MqlRates &r[], const int n);

private:
   void              AddSwing(const MqlRates &r[], const int idx, const int conf, const bool isHigh);
   void              AddBreak(const MqlRates &r[], const int t, const int dir, const bool choch,
                              const int tier, const int levelIdx, const int originIdx);
  };

//+------------------------------------------------------------------+
void CStructureEngine::AddSwing(const MqlRates &r[], const int idx, const int conf, const bool isHigh)
  {
   int i = SwingCount++;
   ArrayResize(Swings, SwingCount, 512);
   Swings[i].idx        = idx;
   Swings[i].confirmIdx = conf;
   Swings[i].isHigh     = isHigh;
   Swings[i].price      = isHigh ? r[idx].high : r[idx].low;
   Swings[i].body       = isHigh ? MathMax(r[idx].open, r[idx].close) : MathMin(r[idx].open, r[idx].close);
  }

//+------------------------------------------------------------------+
void CStructureEngine::AddBreak(const MqlRates &r[], const int t, const int dir, const bool choch,
                                const int tier, const int levelIdx, const int originIdx)
  {
   int i = BreakCount++;
   ArrayResize(Breaks, BreakCount, 256);
   Breaks[i].idx         = t;
   Breaks[i].time        = r[t].time;
   Breaks[i].dir         = dir;
   Breaks[i].choch       = choch;
   Breaks[i].tier        = tier;
   Breaks[i].levelIdx    = levelIdx;
   Breaks[i].level       = (dir > 0) ? r[levelIdx].high : r[levelIdx].low;
   Breaks[i].originIdx   = originIdx;
   Breaks[i].originPrice = (dir > 0) ? r[originIdx].low : r[originIdx].high;
  }

//+------------------------------------------------------------------+
void CStructureEngine::Run(const MqlRates &r[], const int n)
  {
   SwingCount = 0;
   BreakCount = 0;
   ArrayResize(Swings, 0, 512);
   ArrayResize(Breaks, 0, 256);
   ArrayResize(Trend, MathMax(n, 0));
   ArrayResize(ConfH, MathMax(n, 0));
   ArrayResize(ConfL, MathMax(n, 0));
   if(n < 3)
      return;
   ArrayInitialize(Trend, 0);
   ArrayInitialize(ConfH, -1);
   ArrayInitialize(ConfL, -1);

   //--- zigzag pela regra do retrocesso de qualidade
   int zz    = 1;   // +1 perna de alta (procurando topo), -1 perna de baixa
   int hiIdx = 0;
   int loIdx = 0;

   //--- estado da estrutura
   int  trend = 0;
   int  shIdx = -1; // topo a ser rompido (BOS em alta / 1a quebra se indefinida)
   int  slIdx = -1; // fundo a ser rompido (BOS em baixa / 1a quebra se indefinida)
   int  phIdx = -1; // topo valido (protecao) em tendencia de baixa
   int  plIdx = -1; // fundo valido (protecao) em tendencia de alta

   for(int t = 1; t < n; t++)
     {
      //=== 1) confirmacao de topos/fundos ==========================
      if(zz == 1)
        {
         if(r[t].high >= r[hiIdx].high)
            hiIdx = t;
         else
            if(r[t].low < r[hiIdx].low)
              {
               ConfH[t] = hiIdx;
               AddSwing(r, hiIdx, t, true);
               // nivel para BOS: em alta, o topo mais alto desde o ultimo BOS
               if(trend == 1)
                 {
                  if(shIdx < 0 || r[hiIdx].high > r[shIdx].high)
                     shIdx = hiIdx;
                 }
               else
                  if(trend == 0)
                     shIdx = hiIdx;
               // comeca a perna de baixa
               loIdx = hiIdx + 1;
               for(int k = hiIdx + 1; k <= t; k++)
                  if(r[k].low < r[loIdx].low)
                     loIdx = k;
               zz = -1;
              }
        }
      else
        {
         if(r[t].low <= r[loIdx].low)
            loIdx = t;
         else
            if(r[t].high > r[loIdx].high)
              {
               ConfL[t] = loIdx;
               AddSwing(r, loIdx, t, false);
               if(trend == -1)
                 {
                  if(slIdx < 0 || r[loIdx].low < r[slIdx].low)
                     slIdx = loIdx;
                 }
               else
                  if(trend == 0)
                     slIdx = loIdx;
               hiIdx = loIdx + 1;
               for(int k = loIdx + 1; k <= t; k++)
                  if(r[k].high > r[hiIdx].high)
                     hiIdx = k;
               zz = 1;
              }
        }

      //=== 2) quebra para cima ======================================
      bool broke = false;
      int upIdx = (trend == -1) ? phIdx : shIdx;
      if(upIdx >= 0 && upIdx < t)
        {
         double body = MathMax(r[upIdx].open, r[upIdx].close);
         if(r[t].close > body)
           {
            int tier = (r[t].close > r[upIdx].high) ? 1 : 2;
            int lo = upIdx;
            for(int k = upIdx; k <= t; k++)
               if(r[k].low < r[lo].low)
                  lo = k;
            AddBreak(r, t, +1, (trend == -1), tier, upIdx, lo);
            trend = 1;
            plIdx = lo;      // fundo valido deixado antes da quebra
            shIdx = -1;      // proximo BOS precisa de um novo topo confirmado
            slIdx = -1;
            phIdx = -1;
            broke = true;
           }
        }

      //=== 3) quebra para baixo =====================================
      if(!broke)
        {
         int dnIdx = (trend == 1) ? plIdx : slIdx;
         if(dnIdx >= 0 && dnIdx < t)
           {
            double body = MathMin(r[dnIdx].open, r[dnIdx].close);
            if(r[t].close < body)
              {
               int tier = (r[t].close < r[dnIdx].low) ? 1 : 2;
               int hi = dnIdx;
               for(int k = dnIdx; k <= t; k++)
                  if(r[k].high > r[hi].high)
                     hi = k;
               AddBreak(r, t, -1, (trend == 1), tier, dnIdx, hi);
               trend = -1;
               phIdx = hi;
               slIdx = -1;
               shIdx = -1;
               plIdx = -1;
              }
           }
        }

      Trend[t] = trend;
     }
  }

#endif
//+------------------------------------------------------------------+
