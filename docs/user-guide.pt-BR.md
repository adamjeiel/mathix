# Guia de uso do Mathix

Tudo sobre *usar* o Mathix que não cabe na página inicial. [English](user-guide.md) · [Voltar ao README](../README.pt-BR.md)

## Atalhos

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

## Escrevendo código e imagens

- Código: `` `no texto` `` e blocos com três crases, ou, em teclados onde a crase é tecla morta (como o ABNT2), `'no texto'` e blocos com três apóstrofos. O apóstrofo só começa código depois de espaço ou pontuação, então `it's` e `d'água` continuam texto comum.
- Imagens: cole com Ctrl+V. O link é relativo à nota, então os arquivos continuam funcionando em qualquer outro programa de Markdown. Os backups ainda não incluem imagens.

## Fórmulas

- `$...$` é uma fórmula no meio da linha. O `$` de abertura não é seguido de espaço e o de fechamento não vem depois de espaço, então `custa $5 e $6` não é matemática. `\$` é um cifrão comum.
- `$$...$$` é uma fórmula em destaque e pode ocupar várias linhas.
- Suportado: frações, raízes, potências e índices, somatórios, produtórios, integrais, limites, letras gregas, vetores, `\text{...}`, `\mathbb`, `\mathbf`, e as grades `matrix`, `pmatrix`, `bmatrix`, `Bmatrix`, `vmatrix`, `Vmatrix`, `cases`, `align` e `aligned`.
- Se uma fórmula não puder ser desenhada, o popup mostra o texto bruto. Nada se perde e nenhuma janela de erro aparece.
- Ainda não: grades dentro de grades, `array`, `\left\{ ... \right.` em volta de um bloco `aligned`. Mais detalhes em [`docs/development/formula-rendering.md`](development/formula-rendering.md) (em inglês).

## Esquemas de cores

Em Configurações > Aparência > **Esquema de cores** há cinco visuais prontos, cada um com versão escura e clara: Gruvbox (o padrão), Catppuccin, E-Ink, Ecology Green e Gran Turismo. Escolha um e aperte **Aplicar**: o Mathix se repinta na hora. A escolha escuro / claro / sistema, logo acima, continua decidindo qual versão você vê.

Um esquema é só um `appearance.toml` completo, então aplicar um **substitui o seu arquivo de aparência**. Se o arquivo tiver edições suas, o Mathix pergunta antes e guarda o arquivo antigo ao lado, como `appearance.toml.bak`. Depois de aplicar, você pode continuar editando o arquivo à mão ("Editar arquivo de aparência"). Para voltar ao padrão, aplique o Gruvbox.

Dá para criar o seu próprio esquema: copie qualquer arquivo de `src/mathix/ui/resources/themes/` (ou o arquivo que o Mathix gera), mude as cores e use como seu `appearance.toml`.

## Onde ficam as coisas

| O quê | Onde |
| --- | --- |
| Suas notas | A pasta da biblioteca que você escolheu |
| Backups | `~/.mathix/backups/<biblioteca>/` (fora da biblioteca; dá para mudar nas Configurações) |
| Configurações | `~/.config/mathix/config.json` (Windows: `%APPDATA%\mathix\config.json`) |
| Cores, fontes, tamanhos de título | `appearance.toml`, na mesma pasta das configurações (criado pelo botão nas Configurações) |
| Imagens coladas | A pasta de anexos dentro da sua biblioteca (`Anexos` por padrão) |

## A partir do código-fonte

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
