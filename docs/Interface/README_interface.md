# Reclamações Aqui: interface, design, HTML e CSS

Este documento explica a parte visual do projeto: como as páginas foram montadas (HTML), como ganharam aparência (CSS) e por que cada decisão de design foi tomada. Ele foi escrito em linguagem simples para você entender o projeto e conseguir apresentá-lo na ExpoUna.

**Como ler.** Cada parte começa pelo que você pode fazer na prática e só depois explica o porquê. Se você só tem 10 minutos: faça os experimentos da seção 2, leia a seção 3 (o design em palavras simples) e treine o roteiro da seção 7.

## Sumário

1. O que foi entregue
2. Teste primeiro (experimentos)
3. O design em linguagem simples
4. HTML explicado
5. CSS explicado
6. Como as páginas se conversam
7. Roteiro de apresentação
8. Perguntas que podem fazer
9. Checklist de testes
10. Limitações e próximos passos
11. Glossário
12. Créditos

---

## 1. O que foi entregue

Pense em uma casa: o HTML é a planta e as paredes, o CSS é a pintura e a decoração, e o JavaScript é a instalação elétrica que faz as coisas funcionarem.

| Arquivo | Para que serve | Situação |
|---|---|---|
| `index.html` | Página do mapa, com o botão "Fazer uma reclamação" | Refeito |
| `reclame_aqui.html` | Página do formulário de reclamação | Refeito |
| `src/styles/base.css` | Cores, medidas, topo e botões usados nas duas páginas | Novo |
| `src/styles/style_mapa.css` | Estilos só da página do mapa | Novo |
| `src/styles/style_reclama.css` | Estilos só da página do formulário | Substitui o antigo |
| `src/scripts/app.js` | Lógica do mapa | Não foi enviado, não foi alterado |
| `src/scripts/app_reclame.js` | Lógica do envio do formulário | Não foi enviado, não foi alterado |

**Onde colocar cada arquivo:**

```
projeto/
  index.html
  reclame_aqui.html
  src/
    scripts/
      app.js
      app_reclame.js
    styles/
      base.css
      style_mapa.css
      style_reclama.css
```

**Atenção a dois detalhes:**

1. O arquivo do mapa precisa se chamar exatamente `index.html`. O arquivo que você enviou se chamava `index (3).html` (nome de cópia repetida), e a página do formulário aponta para `index.html`.
2. Para mandar pelo WhatsApp sem perder as pastas, compacte tudo em um arquivo `.zip`. Se enviar arquivo por arquivo, quem receber precisa recriar as pastas `src/styles` e `src/scripts`.

**O que foi preservado para não quebrar o trabalho do grupo:**

- Todos os `id` usados pelo JavaScript: `mapa`, `meuFormulario`, `nome`, `email` e `reclamacao`.
- Os caminhos dos scripts (`src/scripts/app.js` e `src/scripts/app_reclame.js`), ainda como `type="module"`.
- O link da biblioteca Leaflet (mapa), na mesma versão.
- A mensagem escondida no console do navegador (o desenho em pontinhos), que foi mantida exatamente como estava.

**Uma mudança que merece atenção:** o campo da reclamação era um `<input type="text">` (uma linha só) e agora é um `<textarea>` (caixa grande, com várias linhas), porque ninguém escreve uma reclamação em uma linha. O `id` e o `name` continuam iguais, e o JavaScript lê o valor do mesmo jeito. Se o `app_reclame.js` procurar especificamente por `input#reclamacao`, avise o colega responsável pelo código.

---

## 2. Teste primeiro (experimentos)

Antes de entender o código, mexa nele e veja o resultado. Salve o arquivo e atualize a página (F5) a cada experimento.

### Experimento 1: trocar a cor do site inteiro

- **Arquivo:** `src/styles/base.css`, bloco `:root`.
- **Faça:** troque `--cor-primaria: #0f5c78;` por `--cor-primaria: #7b2cbf;`.
- **Esperado:** o alfinete do topo, os botões, as bordas ao clicar nos campos e a barra do cartão de dicas ficam roxos, **nas duas páginas**, com uma linha só alterada.
- **Repare:** o botão muda de tom quando você passa o mouse, mas esse tom continua azul. Ele vem de `--cor-primaria-escura`. Troque também essa variável (por exemplo, para `#5a1f8f`) e `--cor-primaria-clara` (por exemplo, para `#efe5f8`).
- **Repare também:** o brilho ao redor do campo selecionado continua azul, porque em `style_reclama.css` esse efeito usa uma cor escrita direto (`rgba(15, 92, 120, 0.18)`). Lição: cores com transparência precisam ser ajustadas à parte.

### Experimento 2: mudar o tamanho da tela

- **Faça:** diminua a largura da janela do navegador aos poucos.
- **Esperado:** abaixo de 820 pixels, o cartão de dicas passa para baixo do formulário (uma coluna só). Abaixo de 520 pixels, o topo da página do mapa fica mais compacto. Abra também no celular.
- **Por quê:** seções 5.2 e 5.3.

### Experimento 3: usar só o teclado

- **Faça:** na página do formulário, aperte a tecla Tab várias vezes, sem usar o mouse.
- **Esperado:** na primeira vez aparece o link "Pular para o conteúdo". Depois, o foco passa por cada botão e campo, sempre com um anel azul bem visível.
- **Por quê:** é a acessibilidade para quem não usa mouse (seção 3.6).

### Experimento 4: errar o e-mail de propósito

- **Faça:** no campo e-mail, digite `abc`, clique em outro campo e depois clique em "Enviar reclamação".
- **Esperado:** a borda do campo fica vermelha e o navegador avisa que o e-mail é inválido. A borda vermelha depende do navegador estar atualizado (recurso `:user-invalid`); sem ela, a mensagem do navegador aparece do mesmo jeito.

### Experimento 5: mudar o arredondamento

- **Arquivo:** `base.css`.
- **Faça:** troque `--raio: 12px;` por `--raio: 0px;` e depois por `--raio: 24px;`.
- **Esperado:** botões e campos ficam quadrados ou bem arredondados. Compare qual passa mais a imagem que o grupo quer.

### Experimento 6: quebrar de propósito

- **Arquivo:** `src/styles/style_mapa.css`.
- **Faça:** apague todo o bloco que começa com `#mapa {` (até a chave de fechamento `}`).
- **Esperado:** o mapa desaparece, porque a caixa fica com altura zero e o Leaflet precisa de uma altura definida. Este é o erro mais comum de quem começa a usar mapas. Desfaça a mudança.
- **Observação:** o mapa depende de internet e do `app.js` do grupo.

---

## 3. O design em linguagem simples

### 3.1 A ideia central

**Uma tela, uma tarefa.** A página do mapa serve para ver o mapa e tem um botão grande para reclamar. A página do formulário serve para escrever a reclamação e tem um botão grande para enviar. Quando cada tela tem uma tarefa clara, qualquer pessoa entende sem precisar de explicação, e isso é o que significa "intuitivo".

### 3.2 A paleta de cores

Poucas cores, calmas e sempre as mesmas nas duas páginas. Cores muito fortes cansam a vista e distraem. Aqui, uma única cor se destaca (um azul-petróleo) e todo o resto é neutro.

| Cor | Código | Onde aparece |
|---|---|---|
| Azul-petróleo (principal) | `#0f5c78` | Botões, alfinete do topo, foco, barra de dicas |
| Azul-petróleo escuro | `#0b4a62` | Botão quando o mouse passa por cima |
| Azul-petróleo bem claro | `#e3eff4` | Fundo suave no topo do formulário |
| Cinza-azulado muito claro | `#f3f6f8` | Fundo das páginas |
| Branco | `#ffffff` | Cartões, topo e campos |
| Quase preto azulado | `#14232b` | Textos principais |
| Cinza médio | `#53656f` | Textos secundários |
| Cinza claro | `#d5dee4` | Bordas |
| Vermelho discreto | `#b3261e` | Campo com erro |

**Legibilidade (contraste).** Por cálculo meu, o texto branco sobre o botão azul tem contraste de cerca de 7,4 para 1, e o texto cinza sobre o fundo claro, cerca de 5,6 para 1. O mínimo recomendado pelas diretrizes de acessibilidade (WCAG) para texto comum é 4,5 para 1. Se quiser mostrar na apresentação, confira os valores em um verificador online, como o WebAIM Contrast Checker.

### 3.3 As letras

O site usa a **fonte do próprio aparelho** (`system-ui`, `Segoe UI`, `Roboto` etc.). Isso tem três vantagens: carrega instantaneamente, não depende de internet e fica familiar para a pessoa, porque é a mesma letra do celular ou do computador dela. Os títulos são grandes e em negrito, e os textos de apoio são menores e mais claros. É a **hierarquia visual**: o olho sabe, sem pensar, o que ler primeiro.

### 3.4 Espaço, cantos e sombras

- **Espaço em branco:** os elementos têm bastante espaço ao redor. Espaço não é desperdício, ele organiza e deixa a tela leve.
- **Cantos arredondados:** passam uma sensação amigável e moderna.
- **Sombras suaves:** os cartões parecem levemente "flutuar" sobre o fundo, o que separa o conteúdo do resto sem usar linhas pesadas.

### 3.5 Consistência

Todas as cores, medidas e botões ficam em um arquivo só (`base.css`) e as duas páginas usam o mesmo. Por isso o topo, o alfinete, os botões e as cores são idênticos nas duas telas. Quem aprende a usar uma página já sabe usar a outra.

### 3.6 Acessibilidade (o que foi feito)

Acessibilidade é fazer o site funcionar para o maior número possível de pessoas, incluindo quem usa teclado, leitor de tela ou tem baixa visão.

- **Link "Pular para o conteúdo":** aparece ao apertar Tab, e leva direto à parte principal da página.
- **Anel de foco visível:** mostra onde o teclado está.
- **Rótulo em todos os campos** (`label`), ligado ao campo: o leitor de tela anuncia o que cada campo pede, e clicar no texto ativa o campo.
- **Marcações com significado:** `header`, `main`, `section`, `aside` e `footer` dizem ao leitor de tela o que é cada parte.
- **Botões e links com no mínimo 44 pixels de altura:** fáceis de tocar no celular.
- **Contraste alto** nos textos (seção 3.2).
- **Menos movimento:** quem pediu isso no aparelho não vê as pequenas animações.
- **Descrição do mapa:** o mapa tem um nome (`aria-label`) para leitores de tela.

### 3.7 Funciona em celular e computador (responsividade)

A tag `viewport` manda o celular usar a largura real da tela, e o CSS reorganiza o layout: no computador o formulário fica ao lado das dicas, e no celular tudo empilha em uma coluna. A página do mapa usa a tela inteira, com o topo em cima e o mapa ocupando todo o resto.

### 3.8 Heurísticas de Nielsen (como o design aplica)

| Heurística | Onde aparece |
|---|---|
| Visibilidade do estado do sistema | Borda azul no campo em uso e vermelha no campo com erro |
| Correspondência com o mundo real | Textos simples, como "Fazer uma reclamação" e "Voltar ao mapa" |
| Controle e liberdade do usuário | Botão "Voltar ao mapa" sempre disponível |
| Consistência e padrões | Mesmo topo, cores e botões nas duas páginas |
| Prevenção de erros | Campos obrigatórios, campo de e-mail que confere o formato, nota "Todos os campos são obrigatórios" |
| Reconhecimento em vez de memorização | Rótulos sempre visíveis e exemplos nos campos |
| Estética e design minimalista | Poucas cores, poucos elementos, uma ação principal por tela |
| Ajuda e documentação | Cartão "Dicas para uma boa reclamação" |

### 3.9 Por que não existe modo escuro

Em apresentações, projetores costumam "lavar" as cores, e telas escuras ficam difíceis de enxergar de longe. O tema claro é mais seguro para a ExpoUna. Dá para criar um modo escuro depois, e as variáveis do `base.css` facilitam isso.

---

## 4. HTML explicado

### 4.1 `index.html` (página do mapa)

**O `<head>` (informações da página):**

```html
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="description" content="Mapa interativo da cidade.">
<title>Mapa | Reclamações Aqui</title>
```

- `charset="UTF-8"`: faz as letras acentuadas (ç, ã, é) aparecerem certas.
- `viewport`: faz o celular usar a largura real da tela. **O arquivo original não tinha isso**, e sem essa linha o site aparece minúsculo no celular.
- `description`: resumo da página para buscadores.
- `title`: o texto que aparece na aba do navegador.

```html
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<link rel="stylesheet" href="src/styles/base.css">
<link rel="stylesheet" href="src/styles/style_mapa.css">
```

Os três arquivos de estilo, **nesta ordem**: primeiro o do Leaflet (a biblioteca do mapa), depois o `base.css` (o que é comum) e por último o específico da página. Quando duas regras brigam, a última ganha, então o nosso CSS consegue ajustar o do Leaflet.

**O `<body>`:**

```html
<body class="pagina-mapa">
```

A classe `pagina-mapa` é uma etiqueta: o `style_mapa.css` usa ela para saber que está estilizando esta página.

```html
<a class="pular-para-conteudo" href="#conteudo">Pular para o mapa</a>
```

O link escondido para quem usa teclado (seção 3.6). O `#conteudo` aponta para o `<main>` que tem `id="conteudo"`.

```html
<header class="topo">
  <a class="marca" href="index.html">
    <span class="marca-icone" aria-hidden="true"></span>
    Reclamações Aqui
  </a>
  <a href="reclame_aqui.html" class="btn btn-primario meu-botao">Fazer uma reclamação</a>
</header>
```

- `<header>`: o cabeçalho da página.
- `.marca`: o nome do site, que também é um link para a página inicial.
- `.marca-icone`: um pequeno alfinete desenhado só com CSS (sem imagem). O `aria-hidden="true"` avisa ao leitor de tela que ele é só decoração.
- O segundo link é o **botão de ação**. Ele aponta para `reclame_aqui.html` (o mesmo destino do botão original). As três classes têm funções diferentes: `btn` é o formato de botão, `btn-primario` é a cor principal e `meu-botao` é o nome original, mantido para ajustes só desta página.

```html
<main id="conteudo">
  <div id="mapa" role="region" aria-label="Mapa interativo da cidade"></div>
</main>
```

- `<main>`: o conteúdo principal.
- `<div id="mapa">`: uma caixa vazia. O `app.js` do grupo chama o Leaflet, que **desenha o mapa dentro dela**. O `id="mapa"` não pode mudar, senão o mapa não aparece.
- `role="region"` e `aria-label`: dão um nome ao mapa para leitores de tela.

```html
<script> console.log(...) </script>
```

A mensagem escondida do console. Ela só aparece para quem abre as ferramentas do desenvolvedor (F12) e não afeta o visual. Foi mantida do arquivo original.

```html
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script type="module" src="src/scripts/app.js"></script>
```

Os scripts ficam no final, depois de todo o conteúdo, porque o JavaScript precisa que a caixa do mapa já exista. A ordem importa: o Leaflet vem primeiro, e o `app.js` usa o que o Leaflet criou. O `type="module"` permite que o `app.js` use `import` e `export`.

### 4.2 `reclame_aqui.html` (página do formulário)

O `<head>` segue a mesma ideia do mapa, com o `base.css` e o `style_reclama.css`.

```html
<body class="pagina-reclama">
```

Etiqueta da página, usada pelo `style_reclama.css`.

**O topo** é igual ao do mapa (nome do site com o alfinete), com um botão "Ver o mapa" no lugar do botão de reclamar. Aqui o botão é `btn-secundario` (só contorno), porque a ação principal desta página é **enviar** a reclamação, e ela tem o botão azul cheio.

```html
<main id="conteudo" class="pagina">
  <div class="titulo-area">
    <h1>Reclamações Aqui</h1>
    <p>Bem-vindo ao nosso site de reclamações! Conte qual é o problema e ajude a melhorar a cidade.</p>
  </div>
```

O `<h1>` é o título principal da página, e só existe um por página. O texto de boas-vindas original foi mantido e ganhou uma frase de convite.

```html
<section class="cartao" aria-labelledby="titulo-formulario">
  <h2 id="titulo-formulario">Registre a sua reclamação</h2>
  <form id="meuFormulario">
```

- `<section>`: um bloco com assunto próprio. O `aria-labelledby` diz que o nome dele é o `<h2>`.
- `<form id="meuFormulario">`: o formulário. **O `id` é usado pelo `app_reclame.js`** para controlar o envio.

**Cada campo tem o mesmo formato:**

```html
<div class="campo">
  <label for="nome">Nome</label>
  <input type="text" id="nome" name="nome" autocomplete="name" placeholder="Digite o seu nome" required>
</div>
```

| Parte | Para que serve |
|---|---|
| `<div class="campo">` | Caixa que agrupa o rótulo e o campo (o CSS dá o espaçamento) |
| `<label for="nome">` | O texto do rótulo. O `for` liga o rótulo ao campo que tem `id="nome"` |
| `type="text"` | Campo de texto comum |
| `id` | Nome interno único, usado pelo `label` e pelo JavaScript |
| `name` | Nome do dado quando o formulário é enviado |
| `autocomplete` | Deixa o navegador sugerir o nome ou o e-mail da pessoa |
| `placeholder` | Exemplo em cinza que some quando a pessoa digita |
| `required` | Impede o envio com o campo vazio |

O campo e-mail usa `type="email"`, que confere sozinho se o formato está certo (tem `@` e domínio). No celular, esse tipo também mostra um teclado com o `@`.

```html
<textarea id="reclamacao" name="reclamacao" rows="6" placeholder="..." required></textarea>
```

O `<textarea>` é a caixa de texto grande. O `rows="6"` define a altura inicial de 6 linhas.

```html
<div class="acoes">
  <button type="submit" class="btn btn-primario btn-enviar">Enviar reclamação</button>
  <a class="btn btn-secundario" href="index.html">Voltar ao mapa</a>
</div>
<p class="nota">Todos os campos são obrigatórios.</p>
```

- `type="submit"`: o botão que envia o formulário.
- O link "Voltar ao mapa" tem o formato de botão, e sai do formulário sem enviar nada.
- `.nota`: um aviso pequeno, para a pessoa saber que não pode deixar campos em branco.

```html
<aside class="cartao dicas" aria-labelledby="titulo-dicas">
  ...
</aside>
```

O `<aside>` é um conteúdo de apoio, que fica ao lado do principal. Aqui são as dicas de como escrever uma boa reclamação.

```html
<footer class="rodape">Projeto acadêmico.</footer>
<script type="module" src="src/scripts/app_reclame.js"></script>
```

O rodapé e, por último, o script do envio.

### 4.3 O que mudou em relação aos arquivos originais

| Item | Antes | Agora | Por quê |
|---|---|---|---|
| Estilo da página do mapa | Escrito dentro do HTML (`<style>`) | Em `base.css` e `style_mapa.css` | Separar estrutura e aparência facilita manter o código |
| Tag `viewport` no mapa | Não tinha | Tem | Sem ela, o celular mostra o site minúsculo |
| Botão do mapa | Link azul solto, "reclama aqui" | Botão no topo, "Fazer uma reclamação" | Mais claro e com tamanho bom para tocar |
| Espaçamento do formulário | Vários `<br>` | Caixas `div` e CSS | `<br>` é para quebrar linha de texto, não para dar espaço |
| Campo da reclamação | `input` de uma linha | `textarea` de várias linhas | Reclamação é um texto longo |
| Rótulos | "nome:", "Email:" | "Nome", "E-mail" | Escrita padronizada |
| Marcações | `div` e parágrafos soltos | `header`, `main`, `section`, `aside`, `footer` | Estrutura com significado, melhor para leitores de tela |
| Dicas | Não existiam | Cartão de dicas | Ajuda a pessoa a escrever melhor |
| Link para pular o topo | Não existia | Existe | Acessibilidade por teclado |

---

## 5. CSS explicado

CSS são regras no formato:

```css
seletor {
  propriedade: valor;
}
```

O **seletor** escolhe quem recebe a regra (por exemplo, `.btn` escolhe tudo que tem a classe `btn`, e `#mapa` escolhe o elemento com o `id` mapa). Cada **propriedade** muda um aspecto, como a cor ou o tamanho.

**Nomes das classes do site:**

| Classe | Significa |
|---|---|
| `.topo` | O cabeçalho |
| `.marca` e `.marca-icone` | O nome do site e o alfinete |
| `.btn`, `.btn-primario`, `.btn-secundario` | Botão em geral, botão azul cheio e botão só com contorno |
| `.meu-botao` | O botão "Fazer uma reclamação" do mapa |
| `.pular-para-conteudo` | O link escondido do teclado |
| `.pagina-mapa` e `.pagina-reclama` | Etiquetas de cada página |
| `.pagina` e `.titulo-area` | A área principal e o título do formulário |
| `.cartao` | Caixa branca com sombra |
| `.campo` | Rótulo e campo do formulário |
| `.acoes`, `.btn-enviar` | Área dos botões do formulário e o botão de enviar |
| `.nota` | Aviso pequeno |
| `.dicas` | Cartão de dicas |
| `.rodape` | O rodapé |

### 5.1 `base.css` (o que as duas páginas compartilham)

**Bloco 1: as variáveis (a caixa de tintas)**

```css
:root {
  --cor-primaria: #0f5c78;
  --cor-fundo: #f3f6f8;
  --raio: 12px;
  --fonte: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
}
```

Variáveis CSS são potes de tinta com nome. Em vez de escrever `#0f5c78` em dez lugares, o CSS escreve `var(--cor-primaria)`. Mudar o pote muda o site inteiro (foi o experimento 1). `:root` significa "a página inteira". Além das cores, o bloco guarda medidas, como `--raio` (arredondamento) e `--sombra`. A `--fonte` é uma lista: se o aparelho não tiver a primeira fonte, usa a segunda, e assim por diante.

**Bloco 2: regras básicas**

```css
*, *::before, *::after { box-sizing: border-box; }
```

Faz com que a largura de uma caixa **inclua** o espaço interno e a borda. Sem isso, uma caixa de 100% de largura com espaço interno "estoura" a tela. É a primeira regra de quase todo site.

`body` define o espaçamento zero, a fonte, o tamanho do texto (`1rem`, que é o tamanho padrão do navegador), a altura da linha (`1.6`, que deixa o texto respirando) e as cores de texto e fundo. O `-webkit-text-size-adjust: 100%` impede que o celular aumente o texto sozinho ao girar a tela.

**Bloco 3: acessibilidade**

```css
.pular-para-conteudo { position: absolute; left: -9999px; ... }
.pular-para-conteudo:focus { left: 0; }
```

O link fica "fora da tela" (`left: -9999px`) e vem para dentro quando recebe o foco do teclado (`:focus`).

```css
:focus-visible { outline: 3px solid var(--cor-primaria); outline-offset: 3px; }
```

`:focus-visible` é o estado de "o teclado está aqui". Desenha um anel azul de 3 pixels, afastado 3 pixels do elemento. Não é enfeite: sem ele, quem usa teclado se perde.

**Bloco 4: o topo**

```css
.topo { display: flex; align-items: center; justify-content: space-between; ... }
```

- `display: flex` coloca os filhos em fileira.
- `justify-content: space-between` empurra o nome para a esquerda e o botão para a direita.
- `align-items: center` alinha tudo no meio da altura.
- `padding: 0.5rem clamp(1rem, 4vw, 2rem)`: o `clamp` escolhe o valor ideal (4% da largura da tela), mas nunca menor que `1rem` nem maior que `2rem`.
- `position: relative; z-index: 1100`: o topo fica por cima de qualquer coisa que se sobreponha a ele.
- `border-bottom` e `box-shadow`: uma linha fina e uma sombra bem leve separam o topo do conteúdo.

**O alfinete (`.marca-icone`):** é um quadrado azul com três cantos bem arredondados (`border-radius: 50% 50% 50% 0`) e um canto reto. Ao girar 45 graus (`transform: rotate(-45deg)`), o canto reto aponta para baixo e vira a ponta do alfinete. O círculo branco é feito pelo `::after`, um elemento extra criado só pelo CSS, centralizado com `top: 50%` e `left: 50%` e uma margem negativa que o desloca metade do próprio tamanho.

**Bloco 5: botões**

```css
.btn { min-height: 44px; padding: 0.65rem 1.25rem; border-radius: var(--raio); cursor: pointer; ... }
```

- `display: inline-flex` com `align-items` e `justify-content: center` centraliza o texto dentro do botão.
- `min-height: 44px` garante um botão fácil de tocar.
- `text-decoration: none` tira o sublinhado dos links que têm formato de botão.
- `transition` suaviza a mudança de cor ao passar o mouse.
- `.btn:active` desloca o botão 1 pixel para baixo ao clicar, o que dá a sensação de pressionar.

`.btn-primario` é azul cheio com texto branco, e escurece ao passar o mouse (`:hover`). `.btn-secundario` só tem contorno azul e ganha um fundo azul-claro no `:hover`. **Regra de ouro do design:** em cada tela, só uma ação principal tem o botão cheio.

**Bloco 6: rodapé.** Texto pequeno, centralizado e em cinza.

**Bloco 7: movimento reduzido**

```css
@media (prefers-reduced-motion: reduce) { ... transition: none !important; ... }
```

Uma `@media` é uma condição. Esta diz: "se a pessoa pediu menos movimento no aparelho, desligue as animações". O `!important` garante que a regra vença as outras.

### 5.2 `style_mapa.css` (só a página do mapa)

```css
.pagina-mapa { display: flex; flex-direction: column; height: 100vh; height: 100dvh; overflow: hidden; }
```

A página vira uma **coluna**: o topo em cima e o resto embaixo. `100vh` é 100% da altura da tela, e `100dvh` é a mesma ideia, mas considera a barra do navegador do celular, que aparece e some (os navegadores antigos ignoram a segunda linha e usam a primeira). `overflow: hidden` evita barras de rolagem, já que o mapa ocupa tudo.

```css
.pagina-mapa main { position: relative; flex: 1; min-height: 0; }
#mapa { position: absolute; top: 0; right: 0; bottom: 0; left: 0; }
```

- `flex: 1` manda o `main` ocupar **todo o espaço que sobrar** depois do topo.
- O `#mapa` é colocado com `position: absolute` e as quatro bordas em zero: ele preenche exatamente a caixa do `main`. Assim o mapa sempre tem altura definida, que é o que o Leaflet exige.

`.meu-botao { white-space: nowrap; }` impede que o texto do botão quebre em duas linhas.

```css
@media (max-width: 520px) { ... }
```

Em telas de até 520 pixels (celulares), o nome do site e o botão ficam um pouco menores.

### 5.3 `style_reclama.css` (só a página do formulário)

**Bloco 1: a página**

```css
.pagina-reclama { display: flex; flex-direction: column; min-height: 100vh; background: linear-gradient(...) ... }
```

A página também é uma coluna, com `min-height: 100vh`, para o rodapé ficar sempre embaixo, mesmo em telas altas e com pouco conteúdo. O fundo é um **degradê** (`linear-gradient`) do azul bem claro, no topo, até o cinza-claro, a 340 pixels de altura. Isso dá profundidade sem pesar.

**Bloco 2: a área principal**

```css
.pagina { display: grid; grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr); gap: 1.5rem; max-width: 1080px; margin: 0 auto; ... }
```

- `display: grid` cria uma grade com linhas e colunas.
- `grid-template-columns: 1.6fr 1fr`: duas colunas. A unidade `fr` é "fração do espaço": a primeira (formulário) é 60% maior que a segunda (dicas). O `minmax(0, ...)` evita que o conteúdo estoure a coluna.
- `gap: 1.5rem` é o espaço entre os cartões.
- `max-width: 1080px` com `margin: 0 auto` limita a largura e centraliza o conteúdo em telas grandes, porque linhas de texto muito largas cansam a leitura.

`.titulo-area { grid-column: 1 / -1; }` faz o título ocupar as duas colunas (da primeira à última linha da grade). O `font-size: clamp(1.9rem, 5vw, 2.8rem)` do título cresce com a tela, dentro de um limite mínimo e máximo, e o `max-width: 60ch` do parágrafo limita a linha a cerca de 60 caracteres, que é o tamanho confortável para ler.

**Bloco 3: cartões.** O `.cartao` é uma caixa branca com borda fina, cantos arredondados (`--raio-grande`) e a sombra suave definida no `base.css`.

**Bloco 4: campos**

```css
.campo input, .campo textarea { width: 100%; padding: 0.8rem 1rem; border: 2px solid var(--cor-borda); border-radius: var(--raio); ... }
```

A vírgula no seletor significa "as duas coisas recebem a mesma regra". O campo ocupa toda a largura, tem borda de 2 pixels, cantos arredondados e `font: inherit` (usa a mesma letra do site, em vez da letra padrão feia dos campos).

- `.campo textarea { min-height: 10rem; resize: vertical; }`: altura mínima confortável, e a pessoa só pode esticar para baixo (para não quebrar o layout).
- `::placeholder`: cor do texto de exemplo (um cinza com contraste suficiente).
- `:focus`: quando o campo está em uso, a borda fica azul e aparece um brilho suave ao redor (`box-shadow`).
- `:user-invalid`: depois que a pessoa mexe e o campo fica errado, a borda fica vermelha.

**Bloco 5: botões do formulário.** `.acoes` coloca os botões em coluna, com espaço entre eles. `.btn-enviar` ocupa toda a largura, um jeito de destacar a ação principal. `.nota` é o aviso pequeno em cinza.

**Bloco 6: dicas.** `.dicas` tem uma barra azul grossa na esquerda (`border-left: 6px solid`), que a diferencia do formulário. A lista usa texto cinza e `.dicas li + li` dá espaço **só entre** os itens (o seletor `li + li` significa "um item que vem depois de outro item").

**Bloco 7: celulares**

```css
@media (max-width: 820px) { .pagina { grid-template-columns: 1fr; } }
```

Em telas de até 820 pixels, a grade passa a ter **uma coluna só**, e as dicas descem para baixo do formulário.

---

## 6. Como as páginas se conversam

1. A pessoa abre `index.html`: vê o mapa (desenhado pelo `app.js`) e o botão "Fazer uma reclamação".
2. Ao clicar, vai para `reclame_aqui.html`.
3. Lá, preenche nome, e-mail e reclamação e clica em "Enviar reclamação". O envio é controlado pelo `app_reclame.js`, que o grupo desenvolveu (este documento não explica essa parte).
4. A qualquer momento, pode voltar ao mapa pelo botão "Ver o mapa", pelo "Voltar ao mapa" ou clicando no nome do site.

---

## 7. Roteiro de apresentação

Tempo sugerido: 3 a 4 minutos. Use frases curtas.

1. **O problema (20 segundos).** "Muita gente vê problemas na cidade e não sabe onde reclamar. Nosso site junta o mapa e o formulário em um lugar só."
2. **Mostre o mapa (30 segundos).** "Esta é a tela inicial: um mapa da cidade e um botão claro para reclamar. Cada tela tem uma tarefa."
3. **Mostre o formulário (40 segundos).** "São só três campos: nome, e-mail e a reclamação. Ao lado, dicas de como escrever bem. Se a pessoa erra o e-mail, o site avisa."
4. **Fale do design (60 segundos).** "Usamos poucas cores, calmas, com um azul-petróleo como destaque, para não cansar a vista. As duas telas têm o mesmo topo, as mesmas cores e os mesmos botões, então quem aprende uma, já sabe usar a outra."
5. **Fale de acessibilidade (40 segundos).** "Dá para usar só com o teclado, o contraste das letras é alto, os botões são grandes para tocar no celular e o layout se adapta a qualquer tela." Faça a demonstração: aperte Tab e mostre o anel azul.
6. **Mostre o celular (20 segundos).** Abra no celular, ou diminua a janela do computador, e mostre as dicas descendo para baixo do formulário.
7. **Encerre (20 segundos).** "Os próximos passos são mensagens de confirmação, mais campos, como categoria e foto, e mais acessibilidade."

---

## 8. Perguntas que podem fazer

| Pergunta | Resposta curta |
|---|---|
| Por que o CSS está em arquivos separados do HTML? | O HTML guarda o conteúdo e o CSS guarda a aparência. Separados, é mais fácil mudar o visual sem mexer na estrutura, e as duas páginas reaproveitam o `base.css`. |
| Por que essas cores? | Poucas cores calmas cansam menos a vista. Só o azul se destaca, e ele marca o que é clicável. |
| O que são as variáveis do CSS? | São potes de tinta com nome. Mudamos uma cor em um lugar só e o site inteiro muda. |
| Como funciona no celular? | A tag `viewport` e as regras `@media` reorganizam o layout em uma coluna. Os botões têm pelo menos 44 pixels de altura. |
| O que é acessibilidade e o que vocês fizeram? | Fazer o site funcionar para todos. Temos rótulos nos campos, foco visível para teclado, link para pular o topo, bom contraste e marcações que leitores de tela entendem. |
| Por que não tem modo escuro? | Projetores lavam as cores, e o tema claro é mais seguro em apresentações. Dá para criar depois. |
| Quem fez a parte do banco de dados e do mapa? | Responda com o que o grupo combinou (esta entrega cobre só interface, HTML e CSS). |
| O que falta? | Mensagem de sucesso depois do envio, categoria, localização e foto na reclamação, e testes em mais aparelhos. |

---

## 9. Checklist de testes

| Teste | Resultado esperado |
|---|---|
| Abrir `index.html` por um servidor (por exemplo, a extensão Live Server do VS Code) | Topo com nome e botão, e o mapa ocupando o resto da tela |
| Clicar em "Fazer uma reclamação" | Vai para a página do formulário |
| Clicar em "Ver o mapa", "Voltar ao mapa" e no nome do site | Volta ao mapa |
| Enviar o formulário vazio | O navegador pede para preencher o primeiro campo |
| Digitar um e-mail inválido | O navegador avisa que o e-mail é inválido |
| Preencher tudo e enviar | O comportamento definido no `app_reclame.js` |
| Usar só a tecla Tab | Link de pular aparece primeiro, e o foco é sempre visível |
| Diminuir a janela a ~375 pixels | Uma coluna, sem barra de rolagem horizontal |
| Aumentar o zoom do navegador para 200% | O texto continua legível e nada sobrepõe |
| Abrir no Chrome, Edge, Firefox e, se possível, no Safari do iPhone | Mesmo visual |
| Abrir o `index.html` com duplo clique (sem servidor) | A página aparece, mas o JavaScript em módulo pode ser bloqueado por alguns navegadores |

---

## 10. Limitações e próximos passos

1. **Não vi os arquivos JavaScript** (`app.js` e `app_reclame.js`). Mantive todos os `id` e caminhos, mas se o JavaScript depende de algo que não está nos arquivos enviados (por exemplo, uma classe ou um elemento extra), ele pode precisar de um ajuste.
2. **Não testei em navegadores nem em aparelhos reais.** Foram feitas apenas conferências automáticas de estrutura: tags fechadas, `id` sem repetição, chaves e parênteses do CSS equilibrados, variáveis todas definidas e todas as classes do HTML com regra no CSS. Faça o checklist da seção 9 antes de apresentar.
3. **O mapa depende de internet** (a biblioteca Leaflet e os ladrilhos do OpenStreetMap vêm da web).
4. **Módulos JavaScript e duplo clique:** alguns navegadores bloqueiam `type="module"` quando a página é aberta direto do computador. Use um servidor local (extensão Live Server do VS Code) ou publique o site.
5. **Sem mensagem de sucesso.** Depois do envio, quem decide o que acontece é o `app_reclame.js`. Seria bom mostrar um aviso, como "Reclamação enviada com sucesso".
6. **O brilho do campo selecionado usa uma cor fixa** (experimento 1). Se o grupo trocar a cor principal, ajuste essa linha.

**Ideias para evoluir:** campos de categoria, localização e foto no formulário; mensagem de sucesso e de erro; modo escuro; logotipo próprio; página de "Sobre o projeto"; contador de reclamações.

---

## 11. Glossário

| Termo | Significado |
|---|---|
| HTML | Linguagem que monta a estrutura da página (textos, campos, botões) |
| CSS | Linguagem que cuida da aparência (cores, tamanhos, posição) |
| JavaScript | Linguagem que faz a página reagir (mapa, envio do formulário) |
| Classe (`class`) | Etiqueta que o HTML coloca em um elemento para o CSS escolher |
| `id` | Nome único de um elemento na página |
| Seletor | A parte do CSS que escolhe quem recebe a regra |
| Variável CSS | Valor com nome, reaproveitável (`var(--cor-primaria)`) |
| Responsivo | Que se adapta a telas de qualquer tamanho |
| `@media` | Condição do CSS, por exemplo "se a tela tiver até 820 pixels" |
| Flexbox (`display: flex`) | Jeito de organizar elementos em fileira ou coluna |
| Grid (`display: grid`) | Jeito de organizar elementos em grade, com linhas e colunas |
| `rem` | Unidade de tamanho baseada na letra padrão do navegador |
| `vw` e `vh` | 1% da largura e da altura da tela |
| Contraste | Diferença entre a cor do texto e a do fundo, que define a legibilidade |
| Acessibilidade | Fazer o site funcionar para todas as pessoas, com ou sem deficiência |
| Leitor de tela | Programa que lê a página em voz alta para pessoas cegas ou com baixa visão |
| Foco | Elemento que está selecionado agora (pelo teclado ou pelo clique) |
| Leaflet | Biblioteca que desenha o mapa na página |
| OpenStreetMap | Projeto colaborativo que fornece os dados do mapa |

---

## 12. Créditos

- Mapa: [Leaflet](https://leafletjs.com/) (licença BSD de 2 cláusulas).
- Dados e imagens do mapa: [OpenStreetMap](https://www.openstreetmap.org/copyright) (colaboradores do OpenStreetMap, licença ODbL). A atribuição aparece no canto do mapa e deve ser mantida.
