# Calradia Viva

Um complemento em português para o mod [Diplomacy 4.litdum](https://steamcommunity.com/sharedfiles/filedetails/?id=1518700104) do Mount & Blade: Warband. Seu personagem anota o que ouve, você sabe por que um nobre gosta ou não de você, guarnições aliadas ajudam em batalha e companheiros levam cartas a lordes distantes. Tudo usa telas que o jogo já tem.

## O que ele faz

- **Companheiros procurados:** entrada "Companheiros que procuro" no diário de missões, com o último lugar informado e há quantos dias. Quem volta ao grupo sai da lista.
- **Serviços e preços:** o que o taverneiro conta e a avaliação de preços ficam na página de cada cidade, em Notas, Locais.
- **Página de viagem:** pretendentes aos tronos, mercadores de livros e de resgates.
- **Memória das relações:** a página de cada nobre registra quando a relação mudou e por quê.
- **Pista dos bandidos:** a última informação recebida fica anotada na missão de caçada.
- **Comparação de itens:** a descrição do item diz se ele é melhor ou pior que o equipado, inclusive no inventário de um companheiro.
- **Avisos das suas terras:** saques, cercos e inimigos por perto ganham destaque quando a terra é sua.
- **Socorro da guarnição:** cidade ou castelo aliado manda alguns homens se um lorde inimigo atacar você perto dos portões.
- **Aldeões em armas:** se atacarem você colado a uma vila sua, parte dos moradores entra na batalha do seu lado, mais gente quanto melhor a relação. Quem morre some da vila.
- **Guarda de mercenários:** enquanto você não tem castelo nem cidade, os mercenários da taverna aceitam guardar uma vila sua por uma semana, paga adiantado (um grupo por vez, até 10 homens). Com castelo ou cidade, use o comissário do Diplomacy.
- **Pista ao inimigo:** quando um lorde inimigo ataca você, dá para dizer que há presa maior perto de um lugar do seu reino. Se ele acreditar, deixa você em paz por 12 horas e vai até lá. O que ele encontrar decide se foi mentira ou traição, com o preço de cada uma. Um companheiro também pode levar a pista numa carta falsa.
- **Socorro por carta:** enquanto você não pode nomear um chanceler, um companheiro leva a um lorde do reino o pedido de socorrer um castelo ou cidade sob cerco. O lorde pesa os planos dele, a relação com você e se tem homens para romper o cerco. Com uma cidade, ou castelo e casamento, use o chanceler do Diplomacy.
- **Recados:** dá para avisar um lorde aliado de um inimigo próximo ou mandar um companheiro levar uma carta pedindo proteção para uma terra sua. O lorde pesa o que está fazendo: larga um saque com relação 10, uma campanha com outro lorde com 20 e um cerco com 40; recuando ou já no encalço de outro inimigo, não vem.
- **Ajuda à vila pilhada:** na sua vila ou na do seu reino, dá para pagar madeira e carpinteiros (o tempo que falta cai pela metade), pôr a tropa para trabalhar (duas a quatro vezes mais rápido, conforme os homens) ou os dois.
- **Treino dos aldeões:** ao vencer os bandidos na missão de treino, os aldeões que você treinou viram recrutas do reino e ficam na vila. Nas suas vilas, são os primeiros a pegar em armas por você, dentro do mesmo limite de gente.
- **Emboscadas:** em até 40% das escoltas de caravana e das missões de gado, um bando da região sai atrás de você, com 60% a 90% da sua tropa. Você luta ou paga a passagem, como o jogo já faz. Na escolta por navio vêm piratas ou saqueadores do mar, e só dá para lutar ou fugir. Vencer rende mais metade do pagamento da missão, até 200 denares.
- **Missões de gado:** com um homem são para cada 5 cabeças, sua tropa toca o rebanho atrás de você, em vez de ele fugir. O exército paga 240 denares por cabeça (eram 100), e a vila passa a dar 100 por cabeça e mais relação. Levar o rebanho entre cidades paga o mesmo do jogo. A experiência não muda.
- **Experiência na derrota:** ao perder uma batalha, você e seus heróis recebem cada um cerca de um quarto da parte que teriam, em média, numa vitória; nunca mais do que nela. Sem inimigo caído, não há ganho. Vale também ao perder ajudando um aliado.

## Como usar

Precisa de Linux, Python 3.11 ou mais novo, Warband na Steam e o Diplomacy 4.litdum assinado na Oficina. O jogo precisa estar fechado, e vale copiar suas partidas antes.

```bash
python3 aplicar.py             # aplica ou atualiza
python3 aplicar.py --desfazer  # volta aos arquivos originais do mod
```

O script acha o mod nas bibliotecas da Steam. Para outra pasta, use `--mod PASTA`. Os arquivos originais ficam guardados em `~/.local/share/warband-pt/calradia-viva`.

Se a Steam atualizar o mod, rode de novo. Se algum ponto do mod tiver mudado, o script para sem gravar nada.

## Testes

```bash
python3 tests/test_aplicar_desfazer.py PASTA_COM_O_MOD_ORIGINAL
python3 tests/test_vilas.py PASTA_COM_O_MOD_ORIGINAL
python3 tests/test_derrota.py PASTA_COM_O_MOD_ORIGINAL
python3 tests/test_recados.py PASTA_COM_O_MOD_ORIGINAL
python3 tests/test_aldeoes.py PASTA_COM_O_MOD_ORIGINAL
python3 tests/test_guarda.py PASTA_COM_O_MOD_ORIGINAL
python3 tests/test_pista.py PASTA_COM_O_MOD_ORIGINAL
python3 tests/test_scripts_nao_falham.py PASTA_COM_O_MOD_ORIGINAL
python3 tests/test_gado.py PASTA_COM_O_MOD_ORIGINAL
python3 tests/test_treino.py PASTA_COM_O_MOD_ORIGINAL
python3 tests/test_emboscada.py PASTA_COM_O_MOD_ORIGINAL
python3 tests/test_relacoes.py PASTA_COM_O_MOD_ORIGINAL
python3 tests/test_socorro_por_carta.py PASTA_COM_O_MOD_ORIGINAL
```

O teste trabalha numa cópia temporária. Ele confere que aplicar duas vezes dá o mesmo resultado e que desfazer devolve os arquivos idênticos. O comportamento dentro do jogo ainda está sendo conferido aos poucos, jogando.

## O que não está aqui

Nenhum arquivo do jogo ou do Diplomacy é distribuído neste repositório: o script altera a cópia que você já tem. Este projeto não tem ligação com a TaleWorlds nem com os autores do Diplomacy.
