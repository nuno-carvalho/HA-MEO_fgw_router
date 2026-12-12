<p align="center">
  <img src="custom_components/meo_fiberchannel/brand/icon@2x.png" alt="Meo fiberchannel" width="160">
</p>

<h1 align="center">Meo fiberchannel</h1>

<p align="center">
  Deteção de presença no Home Assistant através da tabela DHCP de um router de fibra MEO / Altice.
</p>

> **Estado: beta – procuram-se testadores.** Esta integração é recente. Foi testada automaticamente contra um router simulado e o Home Assistant 2026.10, mas ainda não em muitos routers reais. Se algo falhar, ou se tiver uma ideia, por favor [abra uma issue](https://github.com/nuno-carvalho/HA-MEO_fgw_router/issues). Veja [Reportar problemas](#reportar-problemas) para saber o que incluir.

## O que faz

O Meo fiberchannel liga-se ao router por **telnet**, executa o comando `lan/dhcp/show` e lê a tabela de concessões DHCP. Todos os dispositivos que o router conhece são listados no ficheiro `known_devices.yaml` do Home Assistant; aqueles que marcar com `track: true` passam a ser entidades `device_tracker`, que ficam **em casa** (*home*) enquanto o router indicar a concessão como ativa e **fora de casa** (*not_home*) caso contrário.

- Configuração feita inteiramente na interface do Home Assistant – sem editar o `configuration.yaml`.
- Intervalo de atualização configurável (por omissão, 2 minutos).
- Os novos dispositivos são descobertos automaticamente e adicionados ao `known_devices.yaml`.
- As entidades aparecem e desaparecem quando altera o `track:` – sem reiniciar.
- Atributos da entidade: endereço IP, endereço MAC e nome do equipamento.
- Pede nova autenticação se a palavra-passe do router mudar.
- Traduções em inglês e português.

## Código-fonte e créditos

Este projeto é um fork de **[queimadus/fgw_router](https://github.com/queimadus/fgw_router)**, de Bruno Maia (licença MIT), que faz o seguimento de dispositivos no MEO/Altice Fiber Gateway GR241AG através de um `device_tracker` configurado em YAML. Este fork transforma-o numa integração configurada pela interface e substitui o código original, que continua disponível no projeto de origem e no histórico deste repositório.

O código está em [`custom_components/meo_fiberchannel`](custom_components/meo_fiberchannel):

| Ficheiro | Função |
|---|---|
| `router.py` | Cliente telnet, autenticação e leitura da tabela DHCP |
| `known_devices.py` | Lê e atualiza o `known_devices.yaml` |
| `coordinator.py` | Consulta o router no intervalo configurado |
| `device_tracker.py` | Cria as entidades de seguimento |
| `config_flow.py` | Ecrãs de configuração, opções e nova autenticação |
| `brand/` | Ícone mostrado no Home Assistant |

## Requisitos

- Home Assistant **2024.12** ou mais recente (**2026.3** ou mais recente para ver o ícone da integração – veja [Ícone](#ícone)).
- Um router de fibra MEO / Altice com **telnet ativo** (porta 23) que suporte o comando `lan/dhcp/show`.
- O utilizador e a palavra-passe de telnet do router. O projeto original refere `meo` / `meo` como valores de fábrica; os seus podem ser diferentes.

## Instalação

A instalação é feita através do **Marketplace** do Home Assistant:

1. Abra **Definições > Marketplace** e selecione **Adicionar a partir de ligação** (*Add from link*), no canto superior direito.
2. Introduza o endereço completo `https://github.com/nuno-carvalho/HA-MEO_fgw_router/` ou apenas `nuno-carvalho/HA-MEO_fgw_router` e selecione **Adicionar** (*Add*).
3. Ligue a sua conta GitHub quando for pedido. O início de sessão por dispositivo só lê informação pública e nunca vê a sua palavra-passe.
4. Se o tipo de conteúdo não for detetado, escolha **Integração** (*Integration*) em **Tipo** (*Type*) e selecione **Adicionar** outra vez.
5. Abra a página do repositório e selecione **Instalar** (*Install*).
6. **Reinicie o Home Assistant.**

## Configuração

1. Vá a **Definições > Dispositivos e serviços > Adicionar integração** e procure por **Meo fiberchannel**.
2. Preencha o formulário:

   | Campo | Descrição |
   |---|---|
   | Host | Endereço IP do router, por exemplo `192.168.1.254` |
   | Port | Porta de telnet (por omissão **23**) |
   | Username | Utilizador de telnet (sugestão: `meo`) |
   | Password | Palavra-passe de telnet |

   O intervalo de atualização começa nos **2 minutos** e pode ser alterado depois em [Opções](#opções).

   ![Formulário de configuração](docs/images/HA-Meo-Add_Router.png)

3. O Home Assistant testa a ligação. Se falhar, verá uma destas mensagens:
   *Não foi possível ligar ao router*, *Utilizador ou palavra-passe inválidos* ou *O router respondeu, mas não foi possível ler a tabela DHCP*.

### Escolher os dispositivos a seguir

Logo após a configuração, a integração adiciona ao `known_devices.yaml` (na pasta de configuração do Home Assistant) todos os dispositivos listados pelo router, todos com `track: false`:

```yaml
50_91_e3_dd_9f_9d:
  name: 50_91_e3_dd_9f_9d   # é usado o nome que o router indicar, se existir
  mac: 50:91:E3:DD:9F:9D
  icon:
  picture:
  track: false
```

Edite o ficheiro e coloque `track: true` nos dispositivos que lhe interessam, alterando também o `name`, se quiser. Dentro de um intervalo de atualização aparece uma entidade `device_tracker` para cada um deles. Voltar a pôr `false` remove a entidade. As entradas existentes e qualquer outro conteúdo do ficheiro nunca são modificados.

<!-- Captura de ecrã: ![known_devices.yaml](docs/images/known-devices.png) -->
<!-- Captura de ecrã: ![Entidades device_tracker](docs/images/entities.png) -->

### Opções

Prima **Configurar** no cartão da integração para alterar:

- **Intervalo de atualização** (minutos, 1–60; por omissão 2).
- **Seguir novos dispositivos por omissão** – quando ativo, os dispositivos novos são escritos com `track: true` em vez de `false`.

## Ícone

O Home Assistant **2026.3** e posteriores carregam o ícone de uma integração a partir da respetiva pasta `brand/`, pelo que o ícone do Meo fiberchannel aparece ao adicionar a integração, na página *Dispositivos e serviços* e no cartão da integração, sem qualquer passo extra. Em versões mais antigas é mostrado um ícone genérico; a integração funciona da mesma forma.

<!-- Captura de ecrã: ![Cartão da integração](docs/images/integration-card.png) -->

## Resolução de problemas

- **Não é possível ligar** – confirme o IP, e se o telnet está ativo no router e acessível a partir do equipamento onde corre o Home Assistant.
- **Utilizador ou palavra-passe inválidos** – use as credenciais de telnet, não a palavra-passe do Wi-Fi.
- **Não aparecem dispositivos** – confirme que o `track: true` está definido no `known_devices.yaml` e aguarde um intervalo de atualização.
- **Nomes longos aparecem cortados** – o router limita os nomes a 20 caracteres.
- Ative o registo de depuração para ver o que o router devolve:

  ```yaml
  logger:
    logs:
      custom_components.meo_fiberchannel: debug
  ```

## Reportar problemas

Por favor [abra uma issue](https://github.com/nuno-carvalho/HA-MEO_fgw_router/issues) com:

- o modelo e a versão de firmware do router,
- a versão e o tipo de instalação do Home Assistant,
- o registo de depuração à volta do erro (**retire palavras-passe e os endereços MAC que não quer partilhar**),
- o resultado de `lan/dhcp/show`, se a leitura falhou (com o mesmo cuidado).

Ideias e pedidos de novas funcionalidades também são bem-vindos no mesmo sítio.

## Nota de segurança

O telnet não é cifrado. Use esta integração apenas numa rede local de confiança e nunca exponha a porta telnet do router à internet. As credenciais do router ficam guardadas no armazenamento de entradas de configuração do Home Assistant.

## Licença

MIT – veja [LICENSE](LICENSE). Trabalho original © 2023 Bruno Maia.
