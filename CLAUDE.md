# Calradia Viva

Complemento em português para o Diplomacy 4.litdum (Mount & Blade: Warband). `aplicar.py` edita os arquivos de texto compilados do mod já instalado; os recursos maiores moram em módulos próprios; pista dos bandidos, serviços, preços e mercadores ficam nele mesmo. O que o jogador vê está no [README](README.md).

## Regras

- O jogo precisa estar fechado para aplicar: ele lê os arquivos só ao abrir. O script recusa se achar `mb_warband.exe`, mas só quando o alvo é a pasta da Steam.
- Teste sempre numa cópia: `python3 tests/test_aplicar_desfazer.py PASTA_COM_O_MOD_ORIGINAL`.
- Nunca versione arquivo do jogo, do Diplomacy ou partida salva.
- Limite que o jogo não tem (quantidade, prazo, tamanho) é decisão de projeto: diga ao usuário e registre no módulo.
- Nada nosso substitui nem supera o que o jogo ou o Diplomacy já oferecem (comissário, chanceler, tesoureiro). Compare antes de propor e ponha limites que deixem o original melhor. Pedido do Jaime em 26/12/2026.
- Antes de mudar pagamento, recompensa ou força, compare com a missão vizinha do jogo e com outros mods, e leia a conta inteira nos arquivos (ágio, perícia, mercado), não só o preço-base. Mostre a comparação ao propor os valores. O pagamento do gado saiu alto demais no PR 14 e voltou no PR 16 (Jaime, 28/12/2026).
- Lorde, rei e guarnição têm planos próprios. Antes de criar algo que dependa deles, veja o que estão fazendo (grupo: espaço 4 é o plano, 5 é o alvo; `cad_lord_plan` já pesa isso contra a relação) e procure nos arquivos do jogo outros fatores que pesem na decisão. Pedido do Jaime em 26/12/2026.
- Ordem ou promessa que dura horas confere a cada uso se ainda há guerra e se ninguém mudou de reino (`at_war` em `recados.py`): a paz não apaga os espaços sozinha.
- Texto de tela soa como o jogo, medieval e em pt-BR.

## Formato dos arquivos compilados

- Operação: `código número_de_argumentos argumentos...`. Blocos abrem com 4, 6, 7, 11 e 12 e fecham com 3; 5 é o "senão". Bloco 4 em que tudo falha não barra o que vem depois: para barrar uma opção de menu, use o "ou" (0x40000000). Toda edição precisa acertar a contagem de operações do bloco.
- Condição falsa solta num script, fora de bloco, interrompe também quem o chamou. Script nosso chamado pelo jogo fecha tudo num bloco (`contained` em `recados.py`); `tests/test_scripts_nao_falham.py` barra o resto. Foi o que travou todas as batalhas do mapa em 26/12/2026.
- O byte mais alto do argumento diz o tipo (1 registrador, 2 global, 5 tropa, 7 missão, 9 lugar ou grupo, 13 script, 17 local, 22 texto rápido).
- O global 115 é o último interlocutor e continua valendo depois da conversa: não serve para saber se o jogador está conversando.
- O espaço 506 do jogador diz que os companheiros da versão antiga já entraram na lista (`companheiros.py`); não reaproveite.
- Não guarde um texto num espaço (slot): guarde um número pequeno e escolha o texto na hora, como `relacoes.py` faz com os motivos.
- Guarde o identificador do lugar ou da pessoa e remonte o texto quando precisar; não conte com registrador de texto entre um evento e outro.
- Incluir ou remover um texto desloca os números dos seguintes. Comparar com a versão instalada acusa essa diferença sem ser defeito.

## Anotações do jogo

- Página de conceito, cidade, missão e reino: o cabeçalho de operações documenta 8 linhas. Para uma lista sem limite, monte um texto só com um laço.
- Página de personagem: o próprio mod usa as linhas 3 a 15 em rodízio para boatos, com o contador no espaço 45 da tropa. `relacoes.py` entra no mesmo rodízio, só nas linhas 4 a 15, porque a 3 é a de política.
- As missões `qst_blank_quest_*` são vagas do Diplomacy. A 3 é a lista de companheiros. A 2, a 6, a 11 e a 16 marcam faixas no script `get_quest`: não use essas.
- Missão nossa abre com `setup_quest_text` antes de `start_quest`, com doador -1 e os espaços 2, 4 e 6 em -1: o script `cf_is_quest_troop` compara esses três espaços com cada tropa para saber se ela faz parte de uma missão.
- Obra da vila pilhada: o espaço 37 da vila soma 1 a cada 2 horas em `process_village_raids`, e a vila volta quando passa de 100.
- Baixas do inimigo na batalha: grupo 18, zerado no começo de cada encontro. O script `party_give_xp_and_gold` só roda na vitória; a operação 1674 divide por peso (jogador 10, herói 3, soldado 1; lido no executável 1.174 em 0x5490f0) e não passa pelos multiplicadores do `module.ini`. `derrota.py` usa a mesma conta em `menu_total_defeat` e no ramo de derrota de `menu_join_battle`.
- Moradores da vila: a cada 48 horas o jogo junta lavradores (tropas 25 a 29) e mulheres enquanto houver menos de 50 pessoas; não tira ninguém, então os recrutas de `treino.py` ficam.
- Grupo que persegue o jogador: comportamento 4, alvo no grupo do jogador e a marca 65536 desligada, como a caravana da escolta; com iniciativa 0 (1639), não deveria fugir de tropa maior (não conferido no jogo). A conversa de cobrar passagem só existe para os bandos 12 a 16. No mar (terreno 0 ou 8) os bandos com navio são o 18 e o 19; crie na água com 1629 e 1626, e lembre que `adjust_sea_travellers` mexe no rumo deles a cada hora.
- Voluntários da vila: `update_volunteer_troops_in_village` guarda só a tropa (espaço 92) e a quantidade (93), e sorteia as duas de novo a cada 72 horas e a cada mudança de relação com a vila; o que somarmos ali some no sorteio seguinte. A tropa parte da mais baixa da cultura (espaço 19 da vila, 41 da facção), com 10% de chance de subir um nível a cada 10 de relação.
- Rebanho: grupo com espaço 0 igual a 17; o espaço 7 diz que o jogador o conduz. Comportamento 11 foge do jogador (o do jogo), 10 segue (`gado.py`). A cada 12 horas, o jogo para o rebanho a mais de 10 de distância e apaga o que passa de 30.
- Título com `{!}` não é traduzido: troque também o texto em `quests.txt`.
- Espaços já usados: jogador 501 a 511; cidade ou grupo 990 a 994; vila 990, 991, 995, 1010 e 1011; grupo do jogador e guarda 996 a 998; companheiro 992 a 998 e 1001 (pretendente, 996 a 998); grupo de lorde 992 a 995, 999 e 1001 a 1003; grupo do jogador também 993 e 994; lorde e jogador 999 (pista ao inimigo). O 501 é de uma versão antiga e pode ter valor em partidas salvas. Procure o número nos arquivos do mod antes de usar outro.
