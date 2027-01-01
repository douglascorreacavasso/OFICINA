# OFICINA

**Projeto independente — candidato de desenvolvimento (P05). Não instalado, não homologado como produto final.**

## Escopo funcional e arquitetura

Natureza: Programa de mecatrônica civil, variante de ROBOFICINA.

Design e fluxo: Três áreas: projeto e peças, circuito/firmware, simulação e relatórios. Bancada CAD, componentes e validação de tolerâncias; visão 3D e documentação. Hardware físico somente em ambiente autorizado e supervisionado.

Arquitetura de código e contratos: econstrutor/project; cad_adapter; circuit_adapter; firmware_builder; simulation/{scene,constraints}; validation; ui/{cad,circuito,firmware,simulacao}. Separar projeto de execução e deixar simulações isoladas.

Motores, reuso e integrações: ROBOFICINA, METRON, SCAN3D, MATÉRIA, MOTRIZ, motores CAD/circuito existentes após inventário/licenças.

Etapas/dependências de execução futura: Import/export CAD civil simples > simulação de componentes > projeto benigno de referência > teste de integração; conceitos de captação energética ficam no estudo de viabilidade, sem parâmetros perigosos.

Testes e critério de aceite: Dimensões, integridade, colisões, componentes incompatíveis, balanço energético simulado, segurança física e trilha de revisão. Nenhuma promessa de funcionamento físico sem validação independente.

Vistas propostas: P05-T01 Projeto e peças  |  P05-T02 Circuito/firmware  |  P05-T03 Simulação & relatório  |  Índice

## Evidência anterior e limites

Inventário R3 v6, 31/12/2026: R9.2 130 software,41 smoke,58 papéis funcionais EPS,21 fontes,12 fases; 0 peças internas observadas

R9.2 estudo documental, interior exato HOLD, proxy sem escala, sem CAD dimensionado, hardware/fabricação ou publicação. R10 adendo 12 grupos/12 casos propostos/0 executados,10 arquivos anteriores exatos,0 mudanças modelos. P05/P34 mesmo host. ZIP R9.1 antigo (não contém prova de R9.2/R10).

Arquivo ZIP candidato original verificado por SHA256; seleção não destrutiva de texto..

## Publicação e dependências

Esta seleção preserva apenas fontes textuais próprias revisadas, testes e fixtures sintéticas identificadas. Exclui executáveis, imagens, dados privados, capturas, provas locais, backups e fornecedores com aprovação pública pendente. Não equivale ao pacote executável completo; executar apenas em ambiente de desenvolvimento auditado. Nenhuma nova suíte foi executada nesta triagem.

- Reuso interno de outros motores e/ou ativos não redistribuído: verificar direitos antes de compor publicação executável.

## R11 — bancada documental pública executável
A seleção pública agora inicia sem o ícone e fornecedores não redistribuídos. O caminho
local independente implementa caixas AABB (candidato visual), faixa nominal com
incerteza (dentro, fora, indeterminado), reconciliação de contagem e netlist
documental R/C/L. Cada resultado local identifica seu backend. Os adaptadores
originais permanecem quando o conjunto de fornecedores está presente. Não é
homologação de motores externos nem prova física, fabricação, calibração ou energia.
O relatório lista cada eixo de peça explicitamente ligado e os não ligados; consistência
dos dados declarados não significa cobertura completa. A saída inclui recibo SHA-256,
sequência de eventos textuais e verificação por replay da revisão atual; a interface
não exporta se peças, netlist, manifesto ou medidas tiverem mudado sem nova execução.
O destino do relatório deve ser novo, sem sobrescrever arquivos.
A ponte Mesa3D/fixture licenciada anteriormente continua opcional e não redistribuída;
o teste nativo só ocorre se o fixture estiver presente. Nenhum equipamento comandado.

Testes: `python -m unittest discover -s tests -q`; `python qa.py`; smoke Tk oculto
(`PYTHONPATH=.`): `python tests/smoke_r11_documentary.py`.
