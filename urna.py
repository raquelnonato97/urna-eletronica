# Alunos: Amanda Pereira, Ana Carolina Cesar Ambrizi , 
# Luis Gustavo Geronimo , Maisa Teixeira da Silva, Raquel

import builtins  # importa recursos internos do Python
import os        # importa funções para verificar e manipular arquivos e pastas
import pickle    # importa biblioteca para gravar e ler dados em arquivo binário

if not hasattr(builtins, "sentinel"):  # verifica se o atributo sentinel existe no Python
    builtins.sentinel = lambda *args, **kwargs: object()  # cria o atributo para evitar erro de compatibilidade

try:  # tenta importar a biblioteca de gráficos
    import matplotlib.pyplot as plt  # importa o matplotlib para desenhar os gráficos de barras
except (ImportError, AttributeError):  # captura erro caso a biblioteca não esteja disponível
    plt = None  # define como None para o restante do programa funcionar normalmente

PASTA = os.path.dirname(os.path.abspath(__file__))  # guarda o caminho da pasta onde este script está salvo

CARGOS = [  # lista de tuplas com sigla, nome e quantidade de dígitos de cada cargo
    ("F", "Deputado Federal", 4),
    ("E", "Deputado Estadual", 5),
    ("S", "Senador", 3),
    ("G", "Governador", 2),
    ("P", "Presidente", 2),
]

NOMES_CARGOS = {  # dicionário que converte a sigla do cargo para o nome exibido no boletim
    "F": "Dep. Federal",
    "E": "Dep. Estadual",
    "S": "Senador",
    "G": "Governador",
    "P": "Presidente",
}

ARQUIVO_CANDIDATOS = "candidatos.txt"           # nome padrão do arquivo de candidatos
ARQUIVO_ELEITORES = "eleitores.txt"             # nome padrão do arquivo de eleitores
ARQUIVO_VOTOS = "votos.bin"                     # nome do arquivo binário onde os votos são salvos
ARQUIVO_VOTANTES = "eleitores_que_votaram.txt"  # nome do arquivo que registra os títulos que já votaram
BLOQUEAR_UF_DIFERENTE = False                   # controla se bloqueia eleitor votando fora do seu estado


def resolver_caminho(nome):  # função que localiza o arquivo na pasta atual ou na pasta do script
    if os.path.exists(nome):  # verifica se o arquivo existe no diretório atual
        return nome  # retorna o próprio nome se já encontrou
    return os.path.join(PASTA, nome)  # junta o caminho da pasta do script com o nome do arquivo


def ler_campos(caminho, qtd_campos):  # função que lê um arquivo txt separado por vírgulas
    linhas = []  # lista vazia para armazenar as linhas lidas do arquivo
    for codificacao in ("utf-8-sig", "latin-1"):  # testa duas codificações comuns de texto no Windows
        try:  # tenta abrir e ler o arquivo com a codificação atual
            with open(caminho, "r", encoding=codificacao) as arq:  # abre o arquivo em modo leitura
                linhas = arq.readlines()  # lê todas as linhas do arquivo para a lista
            break  # sai do laço se conseguiu ler sem erro
        except UnicodeDecodeError:  # se der erro de acentuação na leitura
            continue  # passa para a próxima codificação

    validas, ignoradas = [], []  # cria listas para separar linhas corretas das mal formatadas
    for linha in linhas:  # percorre cada linha lida do arquivo
        linha = linha.strip()  # remove espaços extras e quebra de linha das pontas
        if not linha:  # verifica se a linha ficou vazia
            continue  # pula para a próxima linha
        campos = [c.strip() for c in linha.split(",")]  # separa os dados pela vírgula e limpa espaços
        if len(campos) == qtd_campos:  # confere se a linha tem a quantidade exata de colunas
            validas.append(campos)  # adiciona na lista de linhas válidas
        else:  # se tiver campos faltando ou sobrando
            ignoradas.append(linha)  # adiciona na lista de linhas ignoradas
    return validas, ignoradas  # retorna as duas listas


def carregar_eleitores_que_votaram():  # função que carrega os títulos de quem já votou
    votaram = set()  # cria um conjunto vazio para guardar títulos sem repetição
    caminho = resolver_caminho(ARQUIVO_VOTANTES)  # busca o caminho do arquivo de controle
    if os.path.exists(caminho):  # verifica se o arquivo já foi criado antes
        with open(caminho, "r", encoding="utf-8") as arq:  # abre o arquivo em modo leitura
            for linha in arq:  # percorre cada linha do arquivo
                titulo = linha.strip()  # remove espaços e quebra de linha
                if titulo:  # verifica se há algum texto na linha
                    votaram.add(titulo)  # adiciona o título ao conjunto
    return votaram  # retorna o conjunto de títulos que já votaram


def salvar_eleitor_que_votou(titulo):  # função que grava no arquivo o título de quem acabou de votar
    with open(resolver_caminho(ARQUIVO_VOTANTES), "a", encoding="utf-8") as arq:  # abre o arquivo no final (append)
        arq.write(titulo + "\n")  # escreve o título seguido de uma quebra de linha


def carregar_candidatos(nome_arquivo):  # função que lê os candidatos do arquivo txt
    caminho = resolver_caminho(nome_arquivo)  # monta o caminho completo do arquivo
    if not os.path.exists(caminho):  # verifica se o arquivo realmente existe
        print(f"Erro: Arquivo '{nome_arquivo}' não encontrado.")  # avisa que não achou o arquivo
        return []  # retorna uma lista vazia

    digitos_por_cargo = {c: d for c, _, d in CARGOS}  # cria dicionário ligando cada cargo ao seu nº de dígitos
    validas, ignoradas = ler_campos(caminho, 5)  # lê as linhas esperando 5 campos por candidato

    for linha in ignoradas:  # percorre as linhas que vieram com formato errado
        print(f"Linha ignorada (formato inválido): {linha}")  # exibe aviso na tela

    candidatos = []  # lista que vai guardar os dicionários de candidatos válidos
    vistos = set()  # conjunto para evitar cadastro de candidatos duplicados
    for nome, numero, partido, estado, cargo in validas:  # desempacota os 5 campos de cada linha
        cargo = cargo.upper()  # converte a sigla do cargo para letra maiúscula
        estado = estado.upper()  # converte a sigla do estado para letra maiúscula

        if cargo not in digitos_por_cargo or not numero.isdigit() \
                or len(numero) != digitos_por_cargo[cargo]:  # valida se o cargo, número e dígitos estão corretos
            print(f"Linha ignorada (cargo/número inválido): {nome}, {numero}, {cargo}")  # avisa sobre erro na linha
            continue  # pula esse registro inválido

        chave = (cargo, int(numero)) if cargo == "P" else (cargo, estado, int(numero))  # define chave única (nacional para Presidente, estadual para os demais)
        if chave in vistos:  # verifica se já existe candidato com esse número no mesmo cargo/estado
            print(f"Candidato duplicado ignorado: {nome}, {numero}, {cargo}")  # avisa da duplicidade
            continue  # ignora o candidato repetido
        vistos.add(chave)  # registra a chave no conjunto de candidatos já vistos

        candidatos.append({  # adiciona um dicionário com os dados do candidato na lista
            "nome": nome,
            "numero": int(numero),
            "partido": partido.upper(),
            "estado": estado,
            "cargo": cargo,
        })

    print(f"Sucesso! {len(candidatos)} candidato(s) carregado(s) de '{nome_arquivo}'.")  # mostra total carregado
    return candidatos  # retorna a lista de candidatos


def carregar_eleitores(nome_arquivo):  # função que lê os eleitores do arquivo txt
    caminho = resolver_caminho(nome_arquivo)  # monta o caminho completo do arquivo
    if not os.path.exists(caminho):  # verifica se o arquivo existe
        print(f"Erro: Arquivo '{nome_arquivo}' não encontrado.")  # exibe mensagem de erro
        return {}  # retorna um dicionário vazio

    validas, ignoradas = ler_campos(caminho, 5)  # lê as linhas esperando 5 campos por eleitor
    for linha in ignoradas:  # percorre as linhas com erro de formatação
        print(f"Linha ignorada (formato inválido): {linha}")  # avisa na tela

    eleitores = {}  # dicionário que usará o título de eleitor como chave
    for nome, rg, titulo, municipio, estado in validas:  # desempacota os 5 campos do eleitor
        if titulo in eleitores:  # verifica se o título já foi cadastrado antes
            print(f"Título duplicado ignorado: {titulo} ({nome})")  # avisa sobre título repetido
            continue  # pula o registro duplicado
        eleitores[titulo] = {  # salva os dados do eleitor usando o título como chave de busca
            "nome": nome,
            "rg": rg,
            "titulo": titulo,
            "municipio": municipio,
            "estado": estado.upper(),
        }

    print(f"Sucesso! {len(eleitores)} eleitor(es) carregado(s) de '{nome_arquivo}'.")  # mostra total carregado
    return eleitores  # retorna o dicionário de eleitores


def buscar_candidato(candidatos, cargo, numero, estado_eleitor):  # função que procura um candidato pelo número e cargo
    for cand in candidatos:  # percorre toda a lista de candidatos
        if cand["cargo"] == cargo and cand["numero"] == numero:  # verifica se cargo e número batem
            if cargo == "P" or cand["estado"] == estado_eleitor:  # aceita qualquer estado se for Presidente, ou exige mesmo estado nos demais
                return cand  # retorna o dicionário do candidato encontrado
    return None  # retorna None se ninguém for encontrado


def coletar_voto_cargo(candidatos, codigo_cargo, nome_cargo, digitos, estado_eleitor):  # função que coleta o voto de um cargo
    while True:  # repete até o usuário confirmar o voto ou cancelar
        entrada = input(
            f"\nInforme o voto para {nome_cargo} "
            f"({digitos} dígitos | B = Branco | N = Nulo | X = Cancelar votação): "
        ).strip().upper()  # lê a opção digitada e converte para maiúscula

        if entrada == "X":  # verifica se o mesário pediu para cancelar a votação
            return None  # retorna None para indicar cancelamento
        elif entrada == "B":  # verifica se o eleitor escolheu voto em branco
            print("Voto em Branco.")  # exibe confirmação na tela
            escolha = "B"  # guarda 'B' como escolha
        elif entrada == "N":  # verifica se o eleitor digitou 'N' para nulo
            print("Voto Nulo.")  # exibe confirmação na tela
            escolha = "N"  # guarda 'N' como escolha
        elif entrada.isdigit() and len(entrada) == digitos:  # verifica se digitou apenas números com a quantidade certa de dígitos
            numero = int(entrada)  # converte o texto digitado para número inteiro
            candidato = buscar_candidato(candidatos, codigo_cargo, numero, estado_eleitor)  # busca o candidato correspondente
            if candidato:  # se encontrou o candidato válido
                print(f"Candidato {candidato['nome']} | {candidato['partido']}")  # mostra nome e partido do candidato
                escolha = numero  # guarda o número do candidato
            else:  # se o número não pertence a nenhum candidato do estado/cargo
                print("Candidato não encontrado! Voto Nulo.")  # avisa que será contabilizado como nulo
                escolha = "N"  # guarda 'N' como escolha
        else:  # se digitou letras inválidas ou quantidade errada de dígitos
            print("Candidato não encontrado! Voto Nulo.")  # trata entrada inválida como voto nulo
            escolha = "N"  # guarda 'N' como escolha

        if input("Confirma (S ou N)? ").strip().upper() == "S":  # pede confirmação ao eleitor
            return escolha  # retorna o voto confirmado para o cargo


def iniciar_votacao(candidatos, eleitores, eleitores_que_votaram):  # função que controla a sessão de votação
    uf_urna = input("Informe a UF da urna (ex: MG): ").strip().upper()  # pede a sigla do estado onde a urna está
    if len(uf_urna) != 2 or not uf_urna.isalpha():  # valida se a UF tem exatamente 2 letras
        print("UF inválida. Informe a sigla com 2 letras (ex: MG, SP).")  # mostra mensagem de erro
        return  # encerra a função se a UF for inválida

    while True:  # laço para atender vários eleitores em sequência
        titulo = input("\nInforme o Título de Eleitor: ").strip()  # lê o título do eleitor

        if titulo not in eleitores:  # verifica se o título está na lista de eleitores aptos
            print("Erro: Título de Eleitor não encontrado no cadastro.")  # avisa que o título não existe
        elif titulo in eleitores_que_votaram:  # verifica se o título já votou antes
            print("Eleitor já votou. Votação não permitida.")  # bloqueia voto duplicado
        elif BLOQUEAR_UF_DIFERENTE and eleitores[titulo]["estado"] != uf_urna:  # verifica bloqueio de estado caso esteja ativado
            print(f"Eleitor é de {eleitores[titulo]['estado']} e esta urna é de {uf_urna}. "
                  "Votação não permitida.")  # avisa que o estado do eleitor difere da urna
        else:  # eleitor apto e liberado para votar
            eleitor = eleitores[titulo]  # busca os dados completos do eleitor
            print(f"Eleitor: {eleitor['nome']}")  # exibe o nome do eleitor
            print(f"Estado: {eleitor['estado']}")  # exibe o estado do eleitor

            voto = {"UF": uf_urna, "UF_eleitor": eleitor["estado"]}  # cria o dicionário que será salvo no arquivo binário
            cancelado = False  # controla se a votação foi cancelada no meio

            for codigo, nome_cargo, digitos in CARGOS:  # percorre os 5 cargos na ordem obrigatória
                escolha = coletar_voto_cargo(candidatos, codigo, nome_cargo, digitos,
                                             eleitor["estado"])  # coleta o voto do cargo atual
                if escolha is None:  # verifica se o mesário apertou X para cancelar
                    cancelado = True  # marca que a votação foi cancelada
                    break  # interrompe a votação dos próximos cargos
                voto[codigo] = escolha  # salva a escolha do cargo dentro do dicionário voto

            if cancelado:  # se a votação foi cancelada no meio
                print("Votação cancelada. Nenhum voto foi registrado.")  # avisa que nada foi gravado
            else:  # se votou nos 5 cargos até o fim
                with open(resolver_caminho(ARQUIVO_VOTOS), "ab") as arq_bin:  # abre votos.bin em modo append binário
                    pickle.dump(voto, arq_bin)  # grava o dicionário de votos no arquivo binário
                eleitores_que_votaram.add(titulo)  # adiciona o título no conjunto em memória
                salvar_eleitor_que_votou(titulo)   # salva o título no arquivo de texto permanente
                print("\nVoto registrado com sucesso!")  # confirma a gravação do voto

        if input("Registrar novo voto (S ou N)? ").strip().upper() != "S":  # pergunta se outro eleitor vai votar
            break  # volta ao menu principal se a resposta não for S


def apurar_votos(candidatos):  # função que lê votos.bin e soma os resultados
    caminho = resolver_caminho(ARQUIVO_VOTOS)  # pega o caminho do arquivo binário de votos
    if not os.path.exists(caminho):  # verifica se já existem votos gravados
        print("Erro: Nenhum arquivo de votos (votos.bin) encontrado para apuração.")  # avisa se não houver votos
        return None  # retorna None indicando falha na apuração

    contagem = {(c["cargo"], c["estado"], c["numero"]): 0 for c in candidatos}  # cria dicionário zerado para contar votos de cada candidato
    total_nominais = total_brancos = total_nulos = 0  # inicia os contadores gerais em zero

    with open(caminho, "rb") as arq_bin:  # abre o arquivo de votos em modo leitura binária
        while True:  # laço infinito para ler cada voto gravado até o fim do arquivo
            try:  # tenta carregar o próximo dicionário de voto
                voto = pickle.load(arq_bin)  # lê um registro salvo com pickle
            except EOFError:  # captura o erro de fim de arquivo quando não há mais votos
                break  # encerra o laço de leitura

            estado_voto = voto.get("UF_eleitor", voto.get("UF", ""))  # pega o estado do eleitor que fez aquele voto
            for codigo, _, _ in CARGOS:  # percorre cada um dos 5 cargos do voto
                escolha = voto.get(codigo)  # pega o voto registrado para aquele cargo
                if escolha == "B":  # verifica se foi voto em branco
                    total_brancos += 1  # soma 1 nos votos em branco
                elif escolha == "N":  # verifica se foi voto nulo
                    total_nulos += 1  # soma 1 nos votos nulos
                elif isinstance(escolha, int):  # verifica se foi digitado um número de candidato
                    cand = buscar_candidato(candidatos, codigo, escolha, estado_voto)  # localiza o candidato correspondente
                    if cand:  # se o candidato existe no cadastro
                        contagem[(cand["cargo"], cand["estado"], cand["numero"])] += 1  # soma 1 voto para o candidato
                        total_nominais += 1  # soma 1 no total de votos nominais válidos
                    else:  # se o número não corresponde a nenhum candidato
                        total_nulos += 1  # contabiliza como nulo

    print("Apuração concluída com sucesso!")  # exibe confirmação da apuração
    return {  # retorna um dicionário com todos os totais apurados
        "contagem": contagem,
        "nominais": total_nominais,
        "brancos": total_brancos,
        "nulos": total_nulos,
    }


def gera_grafico(titulo, votos):  # função que cria e exibe o gráfico de barras de um cargo
    if not votos:  # verifica se o dicionário de votos está vazio
        return  # não gera gráfico se não houver candidatos
    if plt is None:  # verifica se o matplotlib não foi carregado
        print("matplotlib não disponível (pip install matplotlib). Gráfico ignorado.")  # avisa que não vai plotar
        return  # sai da função sem erro

    plt.figure(figsize=(8, 5))  # cria a janela do gráfico com tamanho 8x5
    plt.bar(list(votos.keys()), list(votos.values()), edgecolor="black")  # desenha as barras com nomes e votos
    plt.title(titulo)  # define o título no topo do gráfico
    plt.ylabel("Votos")  # define o texto do eixo vertical
    plt.xticks(rotation=45, ha="right")  # inclina os nomes dos candidatos para não encavalarem
    plt.grid(axis="y", linestyle="--", alpha=0.5)  # adiciona linhas de grade horizontais pontilhadas
    plt.tight_layout()  # ajusta automaticamente as margens para não cortar textos
    plt.show()  # exibe o gráfico na tela


def mostrar_resultados(candidatos, eleitores, resultado):  # função que gera o boletim.txt e chama os gráficos
    total_nominais = resultado["nominais"]  # pega o total de votos nominais
    contagem = resultado["contagem"]  # pega o dicionário com votos por candidato

    linhas = [  # monta as primeiras linhas de cabeçalho do boletim de urna
        "Apuração dos votos:",
        f"Eleitores Aptos: {len(eleitores)}",
        f"Total de Votos Nominais: {total_nominais}",
        f"Brancos: {resultado['brancos']}",
        f"Nulos: {resultado['nulos']}",
        "",
    ]

    ordem = {codigo: i for i, (codigo, _, _) in enumerate(CARGOS)}  # define a ordem numérica dos cargos (F=0, E=1, ...)
    votados = []  # lista para guardar apenas candidatos que receberam pelo menos 1 voto
    for cand in candidatos:  # percorre todos os candidatos cadastrados
        qtd = contagem.get((cand["cargo"], cand["estado"], cand["numero"]), 0)  # busca quantos votos o candidato teve
        if qtd > 0:  # verifica se teve algum voto
            votados.append((cand, qtd))  # adiciona a tupla (candidato, votos) na lista
    votados.sort(key=lambda item: (ordem[item[0]["cargo"]], -item[1]))  # ordena por cargo e do mais votado para o menos votado

    for cand, qtd in votados:  # percorre os candidatos votados já ordenados
        pct = qtd / total_nominais * 100 if total_nominais > 0 else 0.0  # calcula o percentual sobre os votos nominais
        linhas.append(
            f"Candidato: {cand['nome']} | Cargo: {NOMES_CARGOS[cand['cargo']]} | "
            f"Estado: {cand['estado']} | Votos: {qtd} ({pct:.1f}%)"
        )  # formata e adiciona a linha do candidato no boletim

    texto = "\n".join(linhas)  # junta todas as linhas em um único texto separado por quebras de linha
    with open(resolver_caminho("boletim.txt"), "w", encoding="utf-8") as arq:  # abre boletim.txt em modo escrita
        arq.write(texto + "\n")  # grava todo o resultado no arquivo

    print("\n" + "=" * 65)  # imprime linha divisória
    print(texto)  # exibe o boletim completo no terminal
    print("=" * 65)  # imprime linha divisória
    print("Boletim de urna salvo em 'boletim.txt'!")  # confirma que o arquivo foi salvo

    for codigo, nome_cargo, _ in CARGOS:  # percorre os 5 cargos para gerar um gráfico para cada um
        votos_cargo = {}  # dicionário que vai guardar {nome: votos} do cargo atual
        for cand in candidatos:  # percorre todos os candidatos
            if cand["cargo"] == codigo:  # filtra apenas candidatos daquele cargo
                rotulo = cand["nome"]  # usa o nome do candidato como etiqueta no eixo X
                if rotulo in votos_cargo:  # se houver dois candidatos com mesmo nome
                    rotulo = f"{rotulo} ({cand['estado']})"  # acrescenta o estado para diferenciar
                votos_cargo[rotulo] = contagem.get(
                    (cand["cargo"], cand["estado"], cand["numero"]), 0
                )  # guarda a quantidade de votos do candidato
        gera_grafico(f"Apuração - {nome_cargo}", votos_cargo)  # chama a função para exibir o gráfico do cargo


def main():  # função principal que controla o menu da urna eletrônica
    resultado_apuracao = None  # começa sem apuração feita
    eleitores_que_votaram = carregar_eleitores_que_votaram()  # carrega quem já votou em execuções anteriores

    print("Carregando arquivos padrão...")  # informa o carregamento inicial
    candidatos = carregar_candidatos(ARQUIVO_CANDIDATOS)  # tenta carregar candidatos.txt automaticamente
    eleitores = carregar_eleitores(ARQUIVO_ELEITORES)  # tenta carregar eleitores.txt automaticamente

    while True:  # laço principal que mantém o menu rodando até escolher sair
        print("\n" + "=" * 40)  # imprime borda superior do menu
        print("       URNA ELETRÔNICA - MENU")  # imprime título do menu
        print("=" * 40)  # imprime linha divisória
        print(f"Candidatos: {len(candidatos)} | Eleitores: {len(eleitores)}")  # mostra quantos registros estão na memória
        print("1 - Ler arquivo de candidatos")  # opção 1 do menu
        print("2 - Ler arquivo de eleitores")   # opção 2 do menu
        print("3 - Iniciar votação")            # opção 3 do menu
        print("4 - Apurar votos")               # opção 4 do menu
        print("5 - Mostrar resultados")         # opção 5 do menu
        print("6 - Fechar programa")            # opção 6 do menu
        print("=" * 40)  # imprime borda inferior do menu

        opcao = input("Escolha uma opção: ").strip()  # lê a opção digitada pelo mesário
        dados_carregados = bool(candidatos) and bool(eleitores)  # verifica se candidatos e eleitores já foram carregados

        if opcao == "1":  # se escolheu carregar arquivo de candidatos
            nome = input(f"Arquivo de candidatos (Enter = {ARQUIVO_CANDIDATOS}): ").strip()  # pede o nome do arquivo
            novos = carregar_candidatos(nome or ARQUIVO_CANDIDATOS)  # carrega o arquivo digitado ou o padrão se apertar Enter
            if novos:  # se a leitura deu certo e trouxe candidatos
                candidatos = novos  # atualiza a lista de candidatos
                resultado_apuracao = None  # zera apuração antiga pois os dados mudaram

        elif opcao == "2":  # se escolheu carregar arquivo de eleitores
            nome = input(f"Arquivo de eleitores (Enter = {ARQUIVO_ELEITORES}): ").strip()  # pede o nome do arquivo
            novos = carregar_eleitores(nome or ARQUIVO_ELEITORES)  # carrega o arquivo digitado ou o padrão se apertar Enter
            if novos:  # se a leitura deu certo e trouxe eleitores
                eleitores = novos  # atualiza o dicionário de eleitores
                resultado_apuracao = None  # zera apuração antiga

        elif opcao == "3":  # se escolheu iniciar a votação
            if not dados_carregados:  # bloqueia se candidatos ou eleitores ainda não foram carregados
                print("Erro: Carregue candidatos e eleitores (opções 1 e 2) antes de votar.")  # avisa o mesário
            else:  # se os arquivos já estão carregados
                iniciar_votacao(candidatos, eleitores, eleitores_que_votaram)  # abre a sessão de coleta de votos
                resultado_apuracao = None  # exige nova apuração após registrar novos votos

        elif opcao == "4":  # se escolheu apurar os votos
            if not dados_carregados:  # bloqueia se não houver dados carregados
                print("Erro: Carregue candidatos e eleitores (opções 1 e 2) antes de apurar.")  # avisa o mesário
            else:  # se tudo estiver carregado
                resultado_apuracao = apurar_votos(candidatos)  # executa a leitura de votos.bin e soma os votos

        elif opcao == "5":  # se escolheu mostrar os resultados e gráficos
            if not dados_carregados:  # bloqueia se não houver dados carregados
                print("Erro: Carregue candidatos e eleitores (opções 1 e 2) primeiro.")  # avisa o mesário
            elif resultado_apuracao is None:  # bloqueia se ainda não rodou a opção 4
                print("Erro: Execute a opção 4 (Apurar votos) antes de mostrar os resultados.")  # avisa o mesário
            else:  # se os dados estão carregados e apurados
                mostrar_resultados(candidatos, eleitores, resultado_apuracao)  # gera boletim.txt e exibe os gráficos

        elif opcao == "6":  # se escolheu encerrar o programa
            print("Encerrando a Urna Eletrônica. Até logo!")  # mensagem de despedida
            break  # sai do laço while e finaliza o programa

        else:  # se digitou qualquer coisa fora de 1 a 6
            print("Opção inválida! Escolha um número de 1 a 6.")  # avisa que a opção não existe


if __name__ == "__main__":  # garante que o programa só inicie ao executar este arquivo diretamente
    main()  # chama a função principal