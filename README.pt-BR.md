# Mathix

**Um caderno para estudar matemática e engenharia, para Linux e Windows.** Notas em Markdown simples no seu próprio disco, fórmulas desenhadas enquanto você escreve, e nada que dependa da internet.

<p>
  <img src="assets/mathix-print-gruvbox-light.png" alt="Mathix com Gruvbox, tema claro" width="49%">
  <img src="assets/mathix-print-catppuccin.png" alt="Mathix com Catppuccin, tema escuro" width="49%">
</p>
<p>
  <img src="assets/mathix-print-e-ink.png" alt="Mathix com E-Ink, tema claro" width="49%">
  <img src="assets/mathix-print-ecology-green.png" alt="Mathix com Ecology Green, tema escuro" width="49%">
</p>

[Site](https://adamjeiel.github.io/mathix/) · [English](README.md) · [Guia de uso](docs/user-guide.pt-BR.md) · [Histórico de mudanças](CHANGELOG.md)

> Os documentos técnicos do projeto estão em inglês.

## O que você tem

- **Arquivos simples.** Suas notas são arquivos `.md` comuns em pastas comuns; edite com qualquer outro programa.
- **Fórmulas onde você escreve.** Digite `$x^2$` ou `$$\frac{a}{b}$$` e deixe o cursor sobre ela: um popup mostra a fórmula como em LaTeX. O arquivo continua com o texto simples.
- **Imagens.** Cole um print: ele é salvo ao lado das suas notas e ligado como Markdown comum.
- **Busca em todas as notas**, painel de símbolos, temas escuro e claro e quatro idiomas (English, Português, Español, Deutsch).
- **Seu visual.** Cinco esquemas de cores prontos (Gruvbox, Catppuccin, E-Ink, Ecology Green, Gran Turismo), cada um com versão escura e clara, e todas as cores, fontes e tamanhos de título em um arquivo de texto, o `appearance.toml`.
- **Seguro e offline.** Salvamento automático com escrita atômica, exclusão vai para a lixeira, backups automáticos, sem conta e sem rede.

## Instalação

**Windows 10 / 11:** baixe `Mathix-<versão>-setup.exe` na [última versão](https://github.com/adamjeiel/mathix/releases/latest) e execute (não precisa de administrador). O Windows pode avisar "O Windows protegeu o computador", porque o instalador não é assinado: clique em **Mais informações** e depois em **Executar assim mesmo**. Há também um `.zip` portátil.

**Ubuntu / Debian / Zorin:** baixe `mathix_<versão>_amd64.deb` na mesma página e rode:

```bash
sudo apt install ./mathix_1.1.0_amd64.deb
```

Outros sistemas, ou para rodar do código-fonte: veja [A partir do código-fonte](docs/user-guide.pt-BR.md#a-partir-do-código-fonte).

## Primeiros passos

1. Clique em **Abrir biblioteca** (embaixo da barra lateral) e escolha uma pasta com suas notas, ou uma pasta vazia.
2. Aperte **Ctrl+N** para criar uma nota e digite. Ela é salva sozinha.
3. Escreva uma fórmula entre cifrões e deixe o cursor sobre ela.

Atalhos, como escrever código e fórmulas e onde o Mathix guarda os arquivos estão no [guia de uso](docs/user-guide.pt-BR.md).

## Para quem desenvolve

Preparação, verificações e convenções: [CONTRIBUTING.md](CONTRIBUTING.md). Como o código se organiza: [ARCHITECTURE.md](ARCHITECTURE.md). Escopo e roteiro: [`docs/development/scope.md`](docs/development/scope.md).

## Licença

Software livre sob a **GNU General Public License v3.0**. Veja [LICENSE](LICENSE).
