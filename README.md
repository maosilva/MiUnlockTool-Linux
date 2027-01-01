# Mi Unlock Tool para Linux

Ferramenta gráfica nativa para Linux, escrita em Python, que solicita à Xiaomi a
autorização para desbloquear o bootloader de aparelhos Xiaomi compatíveis e
executa o processo pelo Fastboot.

> **Aviso:** este é um projeto independente, não oficial e não afiliado à Xiaomi.
> O desbloqueio depende das regras, permissões e prazos definidos pela Xiaomi;
> a ferramenta não os contorna nem garante que todos os aparelhos ou contas
> sejam elegíveis.

## Recursos

- Interface gráfica em Qt (PySide6).
- Login na Conta Xiaomi por navegador integrado, QR Code ou usuário e senha.
- Autenticação com Captcha e verificação em duas etapas quando necessária.
- Detecção do aparelho conectado em modo Fastboot.
- Download opcional do Android Platform-Tools oficial do Google.
- Ajuda para configurar permissões USB (udev) no Linux.
- Seleção da região do servidor de desbloqueio.

## Requisitos

- Linux com ambiente gráfico.
- Python 3.10 ou superior.
- Conexão com a internet para autenticação, dependências e comunicação com os
  serviços da Xiaomi.
- Aparelho Xiaomi compatível, cabo USB e uma Conta Xiaomi elegível.

Na primeira execução, o script tenta instalar as dependências Python
(`requests`, `pycryptodomex` e `PySide6`) e, quando necessário, bibliotecas do
Qt pelo gerenciador de pacotes disponível (`apt`, `dnf`, `pacman` ou `zypper`).
Essa instalação pode solicitar privilégios administrativos. Se a instalação
automática de pacotes Python não funcionar em sua distribuição, use um ambiente
virtual:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install requests pycryptodomex PySide6
```

## Instalação e execução

Clone o repositório e execute o script:

```bash
git clone https://github.com/maosilva/MiUnlockTool-Linux.git
cd MiUnlockTool-Linux
python3 Mi_Unlock_Tool_Linux.py
```

Se criou um ambiente virtual, ative-o antes de iniciar:

```bash
source .venv/bin/activate
python Mi_Unlock_Tool_Linux.py
```

Também é possível instalar ou localizar o `fastboot` pelo sistema. Caso não
esteja disponível, use **Baixar platform-tools** na própria ferramenta para
obter o pacote oficial do Google.

## Como usar

1. Abra a ferramenta e entre na Conta Xiaomi. O navegador integrado é recomendado
   quando for necessário concluir um Captcha ou a verificação em duas etapas.
2. No aparelho, habilite as opções necessárias para desbloqueio nas Opções do
   Desenvolvedor e vincule a mesma Conta Xiaomi em **Status do Mi Unlock**,
   conforme as instruções da Xiaomi.
3. Reinicie o aparelho em modo Fastboot (geralmente **Volume - + Power**) e
   conecte-o ao computador por USB.
4. Se o aparelho não for reconhecido, use **Configurar USB (udev)** e reconecte
   o cabo. Se necessário, baixe o Platform-Tools.
5. Clique em **Detectar Aparelho**, confira as informações e escolha a região
   apropriada antes de iniciar o desbloqueio.
6. Leia e confirme o aviso exibido pela ferramenta para prosseguir.

## Atenção

- **O desbloqueio apaga todos os dados do aparelho.** Faça backup antes de
  continuar.
- A Xiaomi pode exigir que a Conta esteja vinculada ao aparelho, conceder
  permissão específica ou impor um período de espera. Siga as instruções
  apresentadas pela Xiaomi.
- Desbloquear o bootloader pode reduzir a segurança do aparelho e afetar
  garantia, recursos ou aplicativos. Consulte as condições aplicáveis ao seu
  dispositivo e região.
- Se a opção **Manter sessão salva** estiver marcada, a sessão de desbloqueio é
  armazenada localmente em `~/.config/miunlock-linux/session.json`, com
  permissões restritas ao usuário. Desmarque a opção ou use **Sair da conta**
  para remover a sessão salva.

