# Mathix

**Um caderno nativo para Linux para estudar matemática e engenharia.** Notas em Markdown simples no seu próprio disco, fórmulas desenhadas enquanto você escreve, e nada que dependa da internet.

[English](README.md) · [Histórico de mudanças](CHANGELOG.md) · [Arquitetura](ARCHITECTURE.md)

> Esta página é a versão em português do [README.md](README.md). Os documentos técnicos do projeto estão em inglês.

## O que você tem

- **Suas notas são arquivos `.md` comuns** em pastas comuns. O Mathix lê o disco como ele está: mova ou edite arquivos com qualquer outro programa e o Mathix simplesmente mostra.
- **Fórmulas desenhadas onde você escreve.** Digite `$x^2$` ou `$$\frac{a}{b}$$` e deixe o cursor do texto ou o mouse parado sobre ela: um popup mostra a fórmula como num documento LaTeX, inclusive matrizes, `cases` e equações alinhadas. O arquivo continua com o texto simples.
- **Um painel de símbolos** (letras gregas, integrais, somatórios, limites, conjuntos, setas...) que insere o LaTeX no cursor.
- **Imagens.** Cole um print ou um arquivo de imagem: ele é salvo numa pasta de anexos da sua biblioteca (`Anexos` por padrão, configurável) e ligado como Markdown comum, `![](Anexos/img.png)`. Deixe o cursor sobre o link para ver a imagem; clique na imagem na árvore de arquivos para abri-la em tamanho total.
- **Busca em tudo.** Ctrl+Shift+F procura o texto de todas as notas, ignorando maiúsculas e acentos, e abre o resultado na linha certa.
- **Seu visual em um arquivo.** Cores, fontes e tamanhos de título ficam num `appearance.toml` comentado (Configurações > Aparência > "Editar arquivo de aparência"); ao salvar, a janela aberta se atualiza.
- **Seguro por princípio.** Salvamento automático com escrita atômica, aviso (nunca perda de texto) quando uma nota muda no disco por fora, exclusão vai para a lixeira do sistema, e backups `.zip` automáticos das suas notas.
- **Nativo e offline.** Qt Widgets (PySide6): sem Electron, sem navegador embutido, sem conta, sem rede.
- **Quatro idiomas:** English, Português (Brasil), Español e Deutsch.
- **Visual Gruvbox calmo**, escuro ou claro (ou seguindo a área de trabalho), com uma barra lateral compacta que desliza da borda esquerda.

## Instalação

### Ubuntu / Debian / Zorin (recomendado)

Baixe o `mathix_<versão>_amd64.deb` na [última versão](https://github.com/adamjeiel/mathix/releases/latest) e instale. O apt também busca as bibliotecas do sistema que o Qt precisa:

```bash
sudo apt install ./mathix_0.1.1_amd64.deb
```

O Mathix aparece no menu de aplicativos, ou abra com `mathix`. Para remover: `sudo apt remove mathix`. O pacote é feito para o Ubuntu 24.04 (Python 3.12); para outra versão do Python, gere você mesmo com `./packaging/deb/build-deb.sh`.

### Windows 10 / 11

Baixe `Mathix-<versão>-setup.exe` na [última versão](https://github.com/adamjeiel/mathix/releases/latest) e execute. Ele instala só para o seu usuário (sem direitos de administrador) e cria uma entrada no menu Iniciar. O Windows pode avisar "O Windows protegeu o computador", porque o instalador não é assinado: clique em **Mais informações** e depois em **Executar assim mesmo**. Se não puder instalar programas, baixe `Mathix-<versão>-windows-portable.zip`, extraia onde quiser e execute `mathix.exe`. Desinstalar nunca apaga as suas notas. As configurações ficam em `%APPDATA%\mathix`; logs e cache em `%LOCALAPPDATA%\mathix`.

A versão para Windows é nova e foi menos testada que a do Linux; [avise](https://github.com/adamjeiel/mathix/issues) se algo estranho aparecer.

### A partir do código-fonte

Você precisa de **Linux** e **Python 3.11 ou mais novo** (feito e testado no Zorin OS / Ubuntu 24.04).

```bash
sudo apt install python3-venv          # só se o próximo comando reclamar do venv
git clone https://github.com/adamjeiel/mathix.git
cd mathix
python3 -m venv .venv
source .venv/bin/activate
pip install .
mathix
```

Toda vez que abrir um terminal novo, rode `source .venv/bin/activate` dentro da pasta `mathix` antes de usar o `mathix`.

Se o Qt disser que não consegue carregar o plugin de plataforma `xcb`, instale uma biblioteca do sistema que falta e tente de novo:

```bash
sudo apt install libxcb-cursor0
```

**Colocar o Mathix no menu de aplicativos** (só para o seu usuário, sem precisar de administrador):

```bash
mathix --install-desktop      # para desfazer: mathix --uninstall-desktop
```

Outras opções: `mathix --version`, `mathix --help`.

## Primeiros passos

1. Clique em **Abrir biblioteca** (embaixo da barra lateral) e escolha uma pasta com suas notas, ou uma pasta vazia. O Mathix lembra dela.
2. Aperte **Ctrl+N** para criar uma nota. Digite. Ela é salva sozinha um instante depois que você para de digitar.
3. Escreva uma fórmula entre cifrões e deixe o cursor ou o mouse parado sobre ela.
4. Abra **Configurações** (embaixo da barra lateral) para mudar fontes, salvamento automático, grade, barra lateral, backups e idioma. A página **Markdown** lá é uma referência rápida de tudo que o editor entende.

### Atalhos

| Teclas | O que faz |
| --- | --- |
| Ctrl+N | Nova nota (na pasta selecionada) |
| Ctrl+S | Salvar agora |
| Ctrl+B / Ctrl+I | Negrito / itálico no texto selecionado |
| Ctrl+\ | Mostrar ou ocultar a barra lateral |
| Ctrl+Enter | Desenhar a fórmula sob o cursor na hora |
| Ctrl+F | Buscar na nota aberta |
| Ctrl+Shift+F | Buscar em todas as notas |
| Ctrl + roda, Ctrl+`+` / `-` / `0` | Aumentar ou diminuir o texto, voltar ao tamanho |
| F2 / Del | Renomear / mover para a lixeira (na barra lateral) |

### Escrevendo código e imagens

- Código: `` `no texto` `` e blocos com três crases, ou, em teclados onde a crase é tecla morta (como o ABNT2), `'no texto'` e blocos com três apóstrofos. O apóstrofo só começa código depois de espaço ou pontuação, então `it's` e `d'água` continuam texto comum.
- Imagens: cole com Ctrl+V. O link é relativo à nota, então os arquivos continuam funcionando em qualquer outro programa de Markdown. Os backups ainda não incluem imagens.

### Fórmulas

- `$...$` é uma fórmula no meio da linha. O `$` de abertura não é seguido de espaço e o de fechamento não vem depois de espaço, então `custa $5 e $6` não é matemática. `\$` é um cifrão comum.
- `$$...$$` é uma fórmula em destaque e pode ocupar várias linhas.
- Suportado: frações, raízes, potências e índices, somatórios, produtórios, integrais, limites, letras gregas, vetores, `\text{...}`, `\mathbb`, `\mathbf`, e as grades `matrix`, `pmatrix`, `bmatrix`, `Bmatrix`, `vmatrix`, `Vmatrix`, `cases`, `align` e `aligned`.
- Se uma fórmula não puder ser desenhada, o popup mostra o texto bruto. Nada se perde e nenhuma janela de erro aparece.
- Ainda não: grades dentro de grades, `array`, `\left\{ ... \right.` em volta de um bloco `aligned`. Mais detalhes em [`docs/development/formula-rendering.md`](docs/development/formula-rendering.md) (em inglês).

### Onde ficam as coisas

| O quê | Onde |
| --- | --- |
| Suas notas | A pasta da biblioteca que você escolheu |
| Backups | `~/.mathix/backups/<biblioteca>/` (fora da biblioteca; dá para mudar nas Configurações) |
| Configurações | `~/.config/mathix/config.json` (Windows: `%APPDATA%\mathix\config.json`) |
| Cores, fontes, tamanhos de título | `appearance.toml`, na mesma pasta das configurações (criado pelo botão nas Configurações) |
| Imagens coladas | A pasta de anexos dentro da sua biblioteca (`Anexos` por padrão) |

## Para quem desenvolve

```bash
git clone https://github.com/adamjeiel/mathix.git && cd mathix
python3 -m venv .venv && source .venv/bin/activate
pip install -e .[dev]
pre-commit install

ruff check src tests          # verificação de estilo
ruff format --check src tests # formatação
mypy src                      # tipos
pytest                        # testes (QT_QPA_PLATFORM=offscreen em servidor; os testes de janela são pulados sem PySide6)
```

Regras de arquitetura, convenções e como publicar uma versão estão em [ARCHITECTURE.md](ARCHITECTURE.md), [AI-GUIDE.md](AI-GUIDE.md), [CONTRIBUTING.md](CONTRIBUTING.md), [`docs/development/translations.md`](docs/development/translations.md) e [`docs/development/release-checklist.md`](docs/development/release-checklist.md).

## Princípios

1. **Confiabilidade primeiro:** escrita atômica, backups, nada é apagado de vez.
2. **Totalmente offline:** nenhum recurso precisa de rede.
3. **Seus arquivos, seu disco:** o Markdown é a fonte da verdade; o Mathix não tem banco de dados das suas notas.
4. **Interface nativa:** Qt Widgets, sem tecnologia web.
5. **Módulos pequenos e claros:** fáceis de manter por pessoas e por agentes de IA.

## Roteiro

O que está dentro, o que vem depois e o que foi adiado fica em [`docs/development/scope.md`](docs/development/scope.md). A resolução passo a passo de problemas de matemática está planejada como um projeto separado ([ADR 0003](docs/decisions/0003-solving-engine.md)).

## Licença

O Mathix é software livre sob a **GNU General Public License v3.0**. Veja [LICENSE](LICENSE).
