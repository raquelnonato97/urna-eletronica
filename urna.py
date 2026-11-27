# Alunos: Amanda Pereira, Ana Carolina Cesar Ambrizi , 
# Luis Gustavo Geronimo , Maisa Teixeira da Silva, Raquel Nonato

import builtins  # importa recursos internos do Python
import os        # importa funções para verificar arquivos e pastas
import pickle    # importa biblioteca para salvar e ler dados em arquivo binário

if not hasattr(builtins, "sentinel"):  # verifica se o atributo sentinel existe nesta versão do Python
    builtins.sentinel = lambda *args, **kwargs: object()  # cria o atributo para evitar erro ao importar matplotlib

try:  # tenta importar a biblioteca de gráficos
    import matplotlib.pyplot as plt  # importa o matplotlib para gerar os gráficos
    from matplotlib.ticker import MaxNLocator  # importa ferramenta para manter apenas números inteiros no eixo
except Exception:  # captura qualquer erro caso o matplotlib não funcione no computador
    plt = None  # define como None para o restante da urna funcionar sem travar

PASTA = os.path.dirname(os.path.abspath(__file__))  # guarda o caminho da pasta onde este script está salvo

CARGOS = [  # lista com código, nome e quantidade de dígitos de cada cargo na ordem de votação
    ("F", "Deputado Federal", 4),
    ("E", "Deputado Estadual", 5),
    ("S", "Senador", 3),
    ("G", "Governador", 2),
    ("P", "Presidente", 2),
]

NOMES_CARGOS = {  # dicionário para traduzir a sigla do cargo para o nome exibido no boletim
    "F": "Dep. Federal",
    "E": "Dep. Estadual",
    "S": "Senador",
    "G": "Governador",
    "P": "Presidente",
}

ARQUIVO_CANDIDATOS = "candidatos.txt"           # nome padrão do arquivo de candidatos
ARQUIVO_ELEITORES = "eleitores.txt"             # nome padrão do arquivo de eleitores
ARQUIVO_VOTOS = "votos.bin"                     # nome do arquivo binário onde os votos ficam gravados
ARQUIVO_VOTANTES = "eleitores_que_votaram.txt"  # nome do arquivo que guarda quem já votou
BLOQUEAR_UF_DIFERENTE = True                   # DEFINE SE BLOQUEIA ELEITOR VOTANDO EM URNA DE OUTRO ESTADO


def resolver_caminho(nome):  # função que encontra o caminho completo do arquivo
    if os.path.exists(nome):  # verifica se o arquivo existe na pasta atual de execução
        return nome  # retorna o próprio nome se já encontrou
    return os.path.join(PASTA, nome)  # procura o arquivo na mesma pasta onde o script está salvo


def ler_campos(caminho, qtd_campos):  # função que lê um arquivo txt e separa os campos por vírgula
    linhas = []  # lista vazia para guardar as linhas lidas
    for codificacao in ("utf-8-sig", "latin-1"):  # testa duas codificações de texto comuns no Windows
        try:  # tenta abrir o arquivo com a codificação atual
            with open(caminho, "r", encoding=codificacao) as arq:  # abre o arquivo em modo leitura
                linhas = arq.readlines()  # lê todas as linhas para a lista
            break  # encerra o laço se conseguiu ler sem erro
        except UnicodeDecodeError:  # se der erro nos acentos
            continue  # tenta a próxima codificação

    validas, ignoradas = [], []  # cria listas para separar linhas certas das linhas com erro
    for linha in linhas:  # percorre cada linha do arquivo
        linha = linha.strip()  # remove espaços nas pontas e a quebra de linha
        if not linha:  # verifica se a linha está vazia
            continue  # pula para a próxima linha
        campos = [c.strip() for c in linha.split(",")]  # divide a linha nas vírgulas e limpa os espaços
        if len(campos) == qtd_campos:  # verifica se tem a quantidade certa de colunas
            validas.append(campos)  # adiciona na lista de linhas válidas
        else:  # se tiver colunas faltando ou sobrando
            ignoradas.append(linha)  # adiciona na lista de linhas ignoradas
    return validas, ignoradas  # retorna as duas listas


def carregar_eleitores_que_votaram():  # função que carrega os títulos de quem já votou antes
    votaram = set()  # cria um conjunto vazio para guardar os títulos sem repetição
    caminho = resolver_caminho(ARQUIVO_VOTANTES)  # pega o caminho do arquivo de controle
    if os.path.exists(caminho):  # verifica se o arquivo já existe
        with open(caminho, "r", encoding="utf-8") as arq:  # abre o arquivo em modo leitura
            for linha in arq:  # percorre cada linha do arquivo
                titulo = linha.strip()  # remove espaços e quebra de linha
                if titulo:  # verifica se a linha não está vazia
                    votaram.add(titulo)  # guarda o título no conjunto
    return votaram  # retorna os títulos carregados


def salvar_eleitor_que_votou(titulo):  # função que grava no arquivo o título de quem acabou de votar
    with open(resolver_caminho(ARQUIVO_VOTANTES), "a", encoding="utf-8") as arq:  # abre o arquivo no final para acrescentar
        arq.write(titulo + "\n")  # escreve o título e pula uma linha


def carregar_candidatos(nome_arquivo):  # função que lê o arquivo de candidatos e monta uma lista
    caminho = resolver_caminho(nome_arquivo)  # monta o caminho do arquivo
    if not os.path.exists(caminho):  # verifica se o arquivo existe
        print(f"Erro: Arquivo '{nome_arquivo}' não encontrado.")  # exibe mensagem de erro
        return []  # retorna lista vazia

    digitos_por_cargo = {c: d for c, _, d in CARGOS}  # cria dicionário ligando cada cargo ao seu nº de dígitos
    validas, ignoradas = ler_campos(caminho, 5)  # lê o arquivo esperando 5 campos por linha

    for linha in ignoradas:  # percorre as linhas que vieram fora do padrão
        print(f"Linha ignorada (formato inválido): {linha}")  # avisa qual linha foi ignorada

    candidatos = []  # lista que vai guardar os dicionários dos candidatos
    vistos = set()  # conjunto para evitar cadastrar candidatos com número repetido
    for nome, numero, partido, estado, cargo in validas:  # separa os 5 campos de cada candidato
        cargo = cargo.upper()  # deixa a sigla do cargo em maiúsculo
        estado = estado.upper()  # deixa a sigla do estado em maiúsculo

        if cargo not in digitos_por_cargo or not numero.isdigit() \
                or len(numero) != digitos_por_cargo[cargo]:  # confere se o cargo existe e se o número tem os dígitos certos
            print(f"Linha ignorada (cargo/número inválido): {nome}, {numero}, {cargo}")  # avisa sobre o erro
            continue  # pula esse candidato

        chave = (cargo, int(numero)) if cargo == "P" else (cargo, estado, int(numero))  # monta chave única (nacional para Presidente, estadual para os outros)
        if chave in vistos:  # verifica se já existe candidato com esse número no mesmo cargo/estado
            print(f"Candidato duplicado ignorado: {nome}, {numero}, {cargo}")  # avisa sobre duplicidade
            continue  # ignora o repetido
        vistos.add(chave)  # marca essa chave como já cadastrada

        candidatos.append({  # adiciona o dicionário do candidato na lista
            "nome": nome,
            "numero": int(numero),
            "partido": partido.upper(),
            "estado": estado,
            "cargo": cargo,
        })

    print(f"Sucesso! {len(candidatos)} candidato(s) carregado(s) de '{nome_arquivo}'.")  # informa quantos foram lidos
    return candidatos  # retorna a lista de candidatos


def carregar_eleitores(nome_arquivo):  # função que lê o arquivo de eleitores e monta um dicionário
    caminho = resolver_caminho(nome_arquivo)  # monta o caminho do arquivo
    if not os.path.exists(caminho):  # verifica se o arquivo existe
        print(f"Erro: Arquivo '{nome_arquivo}' não encontrado.")  # exibe mensagem de erro
        return {}  # retorna dicionário vazio

    validas, ignoradas = ler_campos(caminho, 5)  # lê o arquivo esperando 5 campos por linha
    for linha in ignoradas:  # percorre as linhas com formato errado
        print(f"Linha ignorada (formato inválido): {linha}")  # avisa qual linha foi ignorada

    eleitores = {}  # dicionário onde a chave será o título de eleitor
    for nome, rg, titulo, municipio, estado in validas:  # separa os 5 campos de cada eleitor
        if titulo in eleitores:  # verifica se o título já apareceu antes
            print(f"Título duplicado ignorado: {titulo} ({nome})")  # avisa sobre título repetido
            continue  # pula o duplicado
        eleitores[titulo] = {  # guarda os dados do eleitor usando o título como chave
            "nome": nome,
            "rg": rg,
            "titulo": titulo,
            "municipio": municipio,
            "estado": estado.upper(),
        }

    print(f"Sucesso! {len(eleitores)} eleitor(es) carregado(s) de '{nome_arquivo}'.")  # informa quantos foram lidos
    return eleitores  # retorna o dicionário de eleitores


def buscar_candidato(candidatos, cargo, numero, estado_eleitor):  # função que procura um candidato pelo número e cargo
    for cand in candidatos:  # percorre a lista de candidatos
        if cand["cargo"] == cargo and cand["numero"] == numero:  # verifica se o cargo e o número batem
            if cargo == "P" or cand["estado"] == estado_eleitor:  # permite qualquer estado para Presidente e exige o mesmo estado nos demais
                return cand  # retorna o candidato encontrado
    return None  # retorna None se não encontrar nenhum candidato


def coletar_voto_cargo(candidatos, codigo_cargo, nome_cargo, digitos, estado_eleitor):  # função que lê e confirma o voto de um cargo
    while True:  # repete até o eleitor confirmar o voto ou o mesário cancelar
        entrada = input(
            f"\nInforme o voto para {nome_cargo} "
            f"({digitos} dígitos | B = Branco | N = Nulo | X = Cancelar votação): "
        ).strip().upper()  # lê o voto digitado e converte para maiúsculo

        if entrada == "X":  # verifica se o mesário pediu para cancelar a votação
            return None  # retorna None indicando cancelamento
        elif entrada == "B":  # verifica se o eleitor escolheu voto em branco
            print("Voto em Branco.")  # exibe mensagem na tela
            escolha = "B"  # registra 'B' como escolha
        elif entrada == "N":  # verifica se o eleitor digitou 'N'
            print("Voto Nulo.")  # exibe mensagem na tela
            escolha = "N"  # registra 'N' como escolha
        elif entrada.isdigit() and len(entrada) == digitos:  # verifica se digitou apenas números com o tamanho certo
            numero = int(entrada)  # converte o texto para número inteiro
            candidato = buscar_candidato(candidatos, codigo_cargo, numero, estado_eleitor)  # busca o candidato no cadastro
            if candidato:  # se encontrou o candidato
                print(f"Candidato {candidato['nome']} | {candidato['partido']}")  # mostra o nome e partido dele
                escolha = numero  # registra o número do candidato
            else:  # se não existe candidato com esse número no estado/cargo
                print("Candidato não encontrado! Voto Nulo.")  # avisa que o voto será nulo
                escolha = "N"  # registra 'N' como escolha
        else:  # se digitou algo inválido ou quantidade errada de dígitos
            print("Candidato não encontrado! Voto Nulo.")  # trata como voto nulo
            escolha = "N"  # registra 'N' como escolha

        if input("Confirma (S ou N)? ").strip().upper() == "S":  # pergunta se confirma o voto
            return escolha  # devolve o voto confirmado


def iniciar_votacao(candidatos, eleitores, eleitores_que_votaram):  # função que conduz a votação e salva no arquivo binário
    uf_urna = input("Informe a UF da urna (ex: MG): ").strip().upper()  # pede o estado onde a urna está instalada
    if len(uf_urna) != 2 or not uf_urna.isalpha():  # verifica se foram digitadas exatamente 2 letras
        print("UF inválida. Informe a sigla com 2 letras (ex: MG, SP).")  # avisa que a UF está errada
        return  # volta para o menu

    while True:  # laço para atender vários eleitores em sequência
        titulo = input("\nInforme o Título de Eleitor: ").strip()  # pede o título do eleitor

        if titulo not in eleitores:  # verifica se o título está cadastrado
            print("Erro: Título de Eleitor não encontrado no cadastro.")  # avisa que não encontrou
        elif titulo in eleitores_que_votaram:  # verifica se esse título já votou antes
            print("Eleitor já votou. Votação não permitida.")  # impede voto duplicado
        elif BLOQUEAR_UF_DIFERENTE and eleitores[titulo]["estado"] != uf_urna:  # verifica se há bloqueio para eleitor de outro estado
            print(f"Eleitor é de {eleitores[titulo]['estado']} e esta urna é de {uf_urna}. "
                  "Votação não permitida.")  # bloqueia eleitor de outra UF
        else:  # eleitor válido e apto a votar
            eleitor = eleitores[titulo]  # busca os dados do eleitor no dicionário
            print(f"Eleitor: {eleitor['nome']}")  # mostra o nome do eleitor
            print(f"Estado: {eleitor['estado']}")  # mostra o estado do eleitor

            voto = {"UF": uf_urna, "UF_eleitor": eleitor["estado"]}  # cria o dicionário que vai guardar os votos desse eleitor
            cancelado = False  # marca se a votação foi interrompida no meio

            for codigo, nome_cargo, digitos in CARGOS:  # passa pelos 5 cargos na ordem obrigatória
                escolha = coletar_voto_cargo(candidatos, codigo, nome_cargo, digitos,
                                             eleitor["estado"])  # coleta o voto do cargo atual
                if escolha is None:  # verifica se a votação foi cancelada
                    cancelado = True  # marca como cancelada
                    break  # sai do laço dos cargos
                voto[codigo] = escolha  # salva a escolha dentro do dicionário voto

            if cancelado:  # se o mesário cancelou no meio
                print("Votação cancelada. Nenhum voto foi registrado.")  # avisa que nada foi salvo
            else:  # se completou os 5 cargos
                with open(resolver_caminho(ARQUIVO_VOTOS), "ab") as arq_bin:  # abre votos.bin em modo acrescentar binário
                    pickle.dump(voto, arq_bin)  # grava o dicionário de votos no arquivo binário
                eleitores_que_votaram.add(titulo)  # adiciona o título no conjunto em memória
                salvar_eleitor_que_votou(titulo)   # salva o título no arquivo de texto permanente
                print("\nVoto registrado com sucesso!")  # avisa que o voto foi gravado

        if input("Registrar novo voto (S ou N)? ").strip().upper() != "S":  # pergunta se outro eleitor vai votar
            break  # encerra a votação e volta ao menu


def apurar_votos(candidatos):  # função que lê votos.bin e conta todos os votos
    caminho = resolver_caminho(ARQUIVO_VOTOS)  # pega o caminho do arquivo binário
    if not os.path.exists(caminho):  # verifica se existem votos salvos
        print("Erro: Nenhum arquivo de votos (votos.bin) encontrado para apuração.")  # avisa se o arquivo não existir
        return None  # retorna None indicando que não houve apuração

    contagem = {(c["cargo"], c["estado"], c["numero"]): 0 for c in candidatos}  # cria contador zerado para cada candidato
    brancos_cargo = {codigo: 0 for codigo, _, _ in CARGOS}  # cria contador zerado de brancos por cargo
    nulos_cargo = {codigo: 0 for codigo, _, _ in CARGOS}    # cria contador zerado de nulos por cargo
    votantes = 0  # conta quantos eleitores votaram no total

    with open(caminho, "rb") as arq_bin:  # abre votos.bin em modo leitura binária
        while True:  # lê registro por registro até chegar ao fim do arquivo
            try:  # tenta carregar o próximo voto salvo
                voto = pickle.load(arq_bin)  # lê um dicionário de voto com pickle
            except EOFError:  # quando chega ao final do arquivo
                break  # encerra a leitura

            votantes += 1  # soma 1 eleitor que compareceu
            estado_voto = voto.get("UF_eleitor", voto.get("UF", ""))  # recupera o estado do eleitor que votou
            for codigo, _, _ in CARGOS:  # percorre os 5 cargos registrados naquele voto
                escolha = voto.get(codigo)  # pega o valor votado no cargo
                if escolha == "B":  # se foi voto em branco
                    brancos_cargo[codigo] += 1  # soma 1 branco nesse cargo
                elif escolha == "N":  # se foi voto nulo
                    nulos_cargo[codigo] += 1  # soma 1 nulo nesse cargo
                elif isinstance(escolha, int):  # se foi um número de candidato
                    cand = buscar_candidato(candidatos, codigo, escolha, estado_voto)  # busca o candidato correspondente
                    if cand:  # se o candidato existe
                        contagem[(cand["cargo"], cand["estado"], cand["numero"])] += 1  # soma 1 voto para ele
                    else:  # se o candidato não existe
                        nulos_cargo[codigo] += 1  # conta como voto nulo

    print("Apuração concluída com sucesso!")  # exibe mensagem de confirmação
    return {  # devolve um dicionário com todos os números da apuração
        "contagem": contagem,
        "nominais": sum(contagem.values()),
        "brancos": sum(brancos_cargo.values()),
        "nulos": sum(nulos_cargo.values()),
        "brancos_cargo": brancos_cargo,
        "nulos_cargo": nulos_cargo,
        "votantes": votantes,
    }


def gera_grafico(titulo, votos, rodape=""):  # função que cria e exibe o gráfico de barras de um cargo
    if not votos:  # verifica se existem dados para desenhar
        return  # sai se o dicionário estiver vazio
    if plt is None:  # verifica se o matplotlib está disponível
        print("matplotlib não disponível (pip install matplotlib). Gráfico ignorado.")  # avisa no terminal
        return  # sai sem dar erro

    nomes = list(votos.keys())  # pega a lista de nomes para o eixo do gráfico
    quantidades = list(votos.values())  # pega a lista de votos de cada barra
    total = sum(quantidades)  # soma o total de votos no cargo para calcular porcentagens

    cores = []  # lista para definir a cor de cada barra
    for nome in nomes:  # percorre os rótulos do gráfico
        if nome == "Branco":  # se for a barra de votos em branco
            cores.append("#bdbdbd")  # usa cinza claro
        elif nome == "Nulo":  # se for a barra de votos nulos
            cores.append("#616161")  # usa cinza escuro
        else:  # se for candidato
            cores.append("#1f77b4")  # usa azul

    altura = max(4.5, 0.6 * len(nomes) + 2)  # ajusta a altura da janela conforme a quantidade de barras
    fig, ax = plt.subplots(figsize=(10, altura))  # cria a figura e os eixos do gráfico
    barras = ax.barh(nomes, quantidades, color=cores, edgecolor="black")  # desenha as barras horizontais
    ax.invert_yaxis()  # coloca o primeiro item no topo do gráfico

    for barra, qtd in zip(barras, quantidades):  # percorre cada barra para escrever o valor ao lado dela
        pct = qtd / total * 100 if total > 0 else 0.0  # calcula o percentual da barra
        ax.text(barra.get_width(), barra.get_y() + barra.get_height() / 2,
                f" {qtd} ({pct:.0f}%)", va="center", fontsize=10)  # escreve quantidade e porcentagem na frente da barra

    ax.set_xlim(0, max(quantidades + [1]) * 1.25)  # dá uma folga à direita para o texto não cortar
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))  # força o eixo X a mostrar só números inteiros
    ax.set_xlabel("Votos")  # define o rótulo do eixo horizontal
    ax.set_title(titulo, fontsize=14, fontweight="bold")  # define o título do gráfico
    ax.grid(axis="x", linestyle="--", alpha=0.4)  # ativa linhas de grade verticais pontilhadas
    ax.set_axisbelow(True)  # coloca a grade atrás das barras

    if rodape:  # se houver texto de resumo para o rodapé
        fig.text(0.5, 0.015, rodape, ha="center", fontsize=10)  # escreve o rodapé centralizado embaixo
    fig.tight_layout(rect=(0, 0.06 if rodape else 0, 1, 1))  # ajusta o espaçamento interno da janela
    plt.show()  # exibe o gráfico na tela


def mostrar_resultados(candidatos, eleitores, resultado):  # função que gera a tabela completa no boletim.txt e exibe os gráficos
    contagem = resultado["contagem"]  # pega o dicionário com a contagem de votos por candidato
    total_nominais = resultado["nominais"]  # pega o total geral de votos nominais nos 5 cargos
    aptos = len(eleitores)  # pega o total de eleitores cadastrados
    votantes = resultado["votantes"]  # pega quantos eleitores compareceram e votaram
    abstencoes = max(0, aptos - votantes)  # calcula quantos eleitores aptos não votaram
    pct_comp = (votantes / aptos * 100) if aptos > 0 else 0.0  # calcula o percentual de comparecimento
    pct_abst = (abstencoes / aptos * 100) if aptos > 0 else 0.0  # calcula o percentual de abstenção
    total_votos = total_nominais + resultado["brancos"] + resultado["nulos"]  # soma todos os votos computados nos 5 cargos
    largura = 86  # define a largura padrão das linhas divisórias da tabela

    linhas = [  # inicia a lista de linhas do boletim de urna
        "=" * largura,  # borda superior do cabeçalho
        "BOLETIM DE URNA - APURAÇÃO COMPLETA".center(largura),  # título centralizado
        "=" * largura,  # linha divisória
        f"Eleitores Aptos:         {aptos}",  # exibe o total de eleitores aptos
        f"Comparecimento:          {votantes} ({pct_comp:.1f}%)",  # exibe quantos votaram e o percentual
        f"Abstenções:              {abstencoes} ({pct_abst:.1f}%)",  # exibe quantos faltaram e o percentual
        "-" * largura,  # linha divisória simples
        f"Total Geral de Votos:    {total_votos} (soma dos 5 cargos)",  # exibe o total de votos somando todos os cargos
        f"Total de Votos Nominais: {total_nominais}",  # exibe o total de votos válidos em candidatos
        f"Total de Brancos:        {resultado['brancos']}",  # exibe o total de votos em branco
        f"Total de Nulos:          {resultado['nulos']}",  # exibe o total de votos nulos
        "=" * largura,  # borda inferior do resumo geral
    ]

    for codigo, nome_cargo, _ in CARGOS:  # percorre cada um dos 5 cargos na ordem obrigatória
        cands_cargo = []  # lista para guardar os candidatos deste cargo e seus votos
        for cand in candidatos:  # percorre todos os candidatos cadastrados
            if cand["cargo"] == codigo:  # filtra apenas os candidatos do cargo atual
                qtd = contagem.get((cand["cargo"], cand["estado"], cand["numero"]), 0)  # pega os votos do candidato
                cands_cargo.append((cand, qtd))  # adiciona o par (candidato, votos) na lista

        cands_cargo.sort(key=lambda item: (-item[1], item[0]["numero"]))  # ordena do mais votado para o menos votado

        validos_cargo = sum(qtd for _, qtd in cands_cargo)  # soma os votos nominais válidos apenas deste cargo
        brancos_c = resultado["brancos_cargo"][codigo]  # pega os votos em branco deste cargo
        nulos_c = resultado["nulos_cargo"][codigo]  # pega os votos nulos deste cargo
        total_cargo = validos_cargo + brancos_c + nulos_c  # calcula o total de votos depositados neste cargo

        linhas.append("")  # adiciona uma linha em branco antes do bloco do cargo
        linhas.append(f"CARGO: {nome_cargo.upper()} ({codigo})")  # escreve o título do cargo
        linhas.append("-" * largura)  # linha divisória do cabeçalho da tabela
        linhas.append(
            f"{'Pos.':<4} | {'Número':<6} | {'Candidato':<22} | {'Partido':<7} | "
            f"{'UF':<2} | {'Votos':>5} | {'% Válidos':>9} | {'% Total':>8}"
        )  # escreve os nomes das colunas alinhadas
        linhas.append("-" * largura)  # linha divisória abaixo das colunas

        if not cands_cargo:  # caso não haja candidatos cadastrados para este cargo
            linhas.append("Nenhum candidato cadastrado para este cargo.")  # exibe aviso na tabela
        else:  # se houver candidatos cadastrados
            for pos, (cand, qtd) in enumerate(cands_cargo, start=1):  # numera a classificação a partir de 1º
                pct_val = (qtd / validos_cargo * 100) if validos_cargo > 0 else 0.0  # calcula % sobre votos válidos do cargo
                pct_tot = (qtd / total_cargo * 100) if total_cargo > 0 else 0.0  # calcula % sobre o total do cargo
                linhas.append(
                    f"{pos:>3}º | {cand['numero']:<6} | {cand['nome'][:22]:<22} | {cand['partido']:<7} | "
                    f"{cand['estado']:<2} | {qtd:>5} | {pct_val:>8.1f}% | {pct_tot:>7.1f}%"
                )  # adiciona a linha formatada de cada candidato na tabela

        pct_b = (brancos_c / total_cargo * 100) if total_cargo > 0 else 0.0  # calcula % de brancos no cargo
        pct_n = (nulos_c / total_cargo * 100) if total_cargo > 0 else 0.0  # calcula % de nulos no cargo
        pct_v = (validos_cargo / total_cargo * 100) if total_cargo > 0 else 0.0  # calcula % de válidos no cargo

        linhas.append("-" * largura)  # linha divisória de fechamento do cargo
        linhas.append(
            f"Votos Nominais (Válidos): {validos_cargo} ({pct_v:.1f}%) | "
            f"Brancos: {brancos_c} ({pct_b:.1f}%) | "
            f"Nulos: {nulos_c} ({pct_n:.1f}%) | "
            f"Total no Cargo: {total_cargo}"
        )  # exibe o resumo completo de votos do cargo
        linhas.append("=" * largura)  # borda inferior do bloco do cargo

    texto = "\n".join(linhas)  # junta todas as linhas em um único texto
    with open(resolver_caminho("boletim.txt"), "w", encoding="utf-8") as arq:  # abre boletim.txt em modo escrita
        arq.write(texto + "\n")  # grava a tabela completa no arquivo

    print("\n" + texto)  # exibe a tabela completa no terminal
    print("Boletim de urna salvo em 'boletim.txt'!")  # confirma a gravação do arquivo

    rodape = (f"Votos no cargo: {votantes} | Eleitores aptos: {aptos} | "
              f"Abstenções: {abstencoes} ({pct_abst:.1f}%)")  # monta o texto de rodapé dos gráficos

    for codigo, nome_cargo, _ in CARGOS:  # gera um gráfico de barras para cada um dos 5 cargos
        itens = []  # lista temporária para ordenar as barras do cargo
        for cand in candidatos:  # percorre todos os candidatos
            if cand["cargo"] == codigo:  # filtra os candidatos deste cargo
                qtd = contagem.get((cand["cargo"], cand["estado"], cand["numero"]), 0)  # pega os votos dele
                itens.append((f"{cand['nome']} ({cand['partido']}/{cand['estado']})", qtd))  # guarda rótulo e votos
        itens.sort(key=lambda item: -item[1])  # ordena do mais votado para o menos votado
        votos_cargo = dict(itens)  # converte a lista ordenada em dicionário
        votos_cargo["Branco"] = resultado["brancos_cargo"][codigo]  # adiciona os votos em branco no gráfico
        votos_cargo["Nulo"] = resultado["nulos_cargo"][codigo]      # adiciona os votos nulos no gráfico
        gera_grafico(f"Apuração - {nome_cargo}", votos_cargo, rodape)  # exibe o gráfico do cargo atual


def main():  # função principal que exibe o menu e controla o fluxo do programa
    candidatos = []  # lista vazia onde os candidatos serão carregados
    eleitores = {}   # dicionário vazio onde os eleitores serão carregados
    resultado_apuracao = None  # começa sem apuração realizada
    eleitores_que_votaram = carregar_eleitores_que_votaram()  # carrega os títulos que já votaram anteriormente

    while True:  # laço infinito que mantém o menu ativo até escolher sair
        print("\n" + "=" * 40)  # imprime borda superior do menu
        print("       URNA ELETRÔNICA - MENU")  # imprime título do menu
        print("=" * 40)  # imprime linha divisória
        status_c = f"{len(candidatos)} carregado(s)" if candidatos else "não carregados"  # texto de status dos candidatos
        status_e = f"{len(eleitores)} carregado(s)" if eleitores else "não carregados"    # texto de status dos eleitores
        print(f"Candidatos: {status_c} | Eleitores: {status_e}")  # mostra na tela se os arquivos já foram lidos
        print("1 - Ler arquivo de candidatos")  # opção 1
        print("2 - Ler arquivo de eleitores")   # opção 2
        print("3 - Iniciar votação")            # opção 3
        print("4 - Apurar votos")               # opção 4
        print("5 - Mostrar resultados")         # opção 5
        print("6 - Fechar programa")            # opção 6
        print("=" * 40)  # imprime borda inferior do menu

        opcao = input("Escolha uma opção: ").strip()  # lê a opção escolhida pelo mesário
        dados_carregados = bool(candidatos) and bool(eleitores)  # verifica se candidatos e eleitores já estão carregados

        match opcao:  # verifica qual opção foi escolhida
            case "1":  # opção 1: carregar candidatos
                resposta = input(f"Deseja ler o arquivo {ARQUIVO_CANDIDATOS} (S ou N)? ").strip().upper()  # pede confirmação
                if resposta == "S":  # se confirmou
                    novos = carregar_candidatos(ARQUIVO_CANDIDATOS)  # lê candidatos.txt
                    if novos:  # se leu com sucesso
                        candidatos = novos  # atualiza a lista de candidatos
                        resultado_apuracao = None  # zera apuração antiga
                else:  # se respondeu diferente de S
                    print("Leitura de candidatos cancelada.")  # avisa que cancelou

            case "2":  # opção 2: carregar eleitores
                resposta = input(f"Deseja ler o arquivo {ARQUIVO_ELEITORES} (S ou N)? ").strip().upper()  # pede confirmação
                if resposta == "S":  # se confirmou
                    novos = carregar_eleitores(ARQUIVO_ELEITORES)  # lê eleitores.txt
                    if novos:  # se leu com sucesso
                        eleitores = novos  # atualiza o dicionário de eleitores
                        resultado_apuracao = None  # zera apuração antiga
                else:  # se respondeu diferente de S
                    print("Leitura de eleitores cancelada.")  # avisa que cancelou

            case "3":  # opção 3: iniciar votação
                if not dados_carregados:  # bloqueia se não carregou candidatos e eleitores antes
                    print("Erro: Execute as opções 1 e 2 antes de iniciar a votação.")  # exibe erro
                else:  # se já carregou tudo
                    iniciar_votacao(candidatos, eleitores, eleitores_que_votaram)  # abre a sessão de votação
                    resultado_apuracao = None  # exige nova apuração após novos votos

            case "4":  # opção 4: apurar votos
                if not dados_carregados:  # bloqueia se não carregou candidatos e eleitores
                    print("Erro: Execute as opções 1 e 2 antes de apurar os votos.")  # exibe erro
                else:  # se já carregou
                    resultado_apuracao = apurar_votos(candidatos)  # lê votos.bin e contabiliza os resultados

            case "5":  # opção 5: mostrar resultados e gráficos
                if not dados_carregados:  # bloqueia se não carregou candidatos e eleitores
                    print("Erro: Execute as opções 1 e 2 primeiro.")  # exibe erro
                elif resultado_apuracao is None:  # bloqueia se ainda não executou a apuração
                    print("Erro: Execute a opção 4 (Apurar votos) antes de mostrar os resultados.")  # exibe erro
                else:  # se tudo estiver pronto
                    mostrar_resultados(candidatos, eleitores, resultado_apuracao)  # gera boletim.txt e mostra os gráficos

            case "6":  # opção 6: sair do sistema
                print("Encerrando a Urna Eletrônica. Até logo!")  # mensagem de encerramento
                break  # interrompe o laço while e fecha o programa

            case _:  # caso digite qualquer outro valor
                print("Opção inválida! Escolha um número de 1 a 6.")  # avisa que a opção não existe


if __name__ == "__main__":  # verifica se o arquivo está sendo executado diretamente
    main()  # inicia o programa