#Daniel Rodrigues Martins 19.1.8147
#TP01 de Aeds2
import argparse
import os

from faker import Faker


# Tamanho máximo de cada campo para o modo FIXO (em bytes)
TAMANHO_MAXIMO_CAMPOS = {
    "matricula": 9,
    "nome": 50,
    "cpf": 11,
    "curso": 30,
    "mae": 30,
    "pai": 30,
    "ano": 4,
    "ca": 5,
}

# Caractere de preenchimento para completar campo fixo
PREENCHIMENTO = b"#"

class Aluno:


    def __init__(self, matricula, nome, cpf, curso, mae, pai, ano, ca):
        self.matricula = matricula
        self.nome = nome
        self.cpf = cpf
        self.curso = curso
        self.mae = mae
        self.pai = pai
        self.ano = ano
        self.ca = ca

    def para_bytes_fixo(self):

        partes = []
        bytes_uteis = 0

        # Para cada campo, eu limito o tamanho e preencho com '#'
        for nome_campo, tamanho_maximo in TAMANHO_MAXIMO_CAMPOS.items():
            valor = getattr(self, nome_campo)  # pega o valor do atributo
            b = valor.encode("utf-8")          # converte para bytes
            bytes_uteis += len(b)              # conta como dado útil 

            # se passou do limite, corto
            if len(b) > tamanho_maximo:
                b = b[:tamanho_maximo]

            # se ficou menor, completo com '#'
            if len(b) < tamanho_maximo:
                falta = tamanho_maximo - len(b)
                b = b + PREENCHIMENTO * falta

            partes.append(b)

        registro = b"".join(partes)
        return registro, bytes_uteis

    def para_bytes_variavel(self):

        texto = "|".join([
            self.matricula,
            self.nome,
            self.cpf,
            self.curso,
            self.mae,
            self.pai,
            self.ano,
            self.ca,
        ])
        b = texto.encode("utf-8")
        return b, len(b)  # aqui todos os bytes são úteis


def gerar_lista_de_alunos(quantidade, seed=42):

    fake = Faker("pt_BR")
    Faker.seed(seed)

    cursos = [
        "Engenharia de Produção",
        "Engenharia Elétrica",
        "Engenharia de Computação",
        "Sistemas de Informação",
        "Administração",
        "Ciência da Computação",
        "Matemática",
        "Física",
        "Química",
        "Engenharia Mecânica",
    ]

    lista = []
    matriculas_usadas = set()

    for _ in range(quantidade):
        # Gera matrícula única com 9 dígitos
        while True:
            matricula = f"{fake.random_number(digits=9):09d}"
            if matricula not in matriculas_usadas:
                matriculas_usadas.add(matricula)
                break

        nome = fake.name()
        cpf_com_pontos = fake.cpf()
        cpf = "".join([d for d in cpf_com_pontos if d.isdigit()])  # deixa só números
        curso = fake.random_element(cursos)
        mae = fake.name_female()
        pai = fake.name_male()
        ano = str(fake.random_int(min=2010, max=2025))
        ca = f"{fake.random_int(min=50, max=100) / 10:.2f}"  # ex: 7.50

        aluno = Aluno(matricula, nome, cpf, curso, mae, pai, ano, ca)
        lista.append(aluno)

    return lista


class DiscoSimples:


    def __init__(self, tamanho_bloco):
        self.tamanho_bloco = tamanho_bloco
        self.blocos = []            # lista de bytearray
        self.usado_por_bloco = []   # quantos bytes foram ocupados em cada bloco
        self.uteis_por_bloco = []   # quantos bytes são de dados úteis (sem preenchimento/cabeçalho)

    #funções internas de apoio 

    def _criar_novo_bloco(self):
        """Cria um novo bloco vazio."""
        self.blocos.append(bytearray(self.tamanho_bloco))
        self.usado_por_bloco.append(0)
        self.uteis_por_bloco.append(0)

    def _garantir_espaco(self, tamanho_necessario):

        if not self.blocos:
            self._criar_novo_bloco()
        elif self.usado_por_bloco[-1] + tamanho_necessario > self.tamanho_bloco:
            self._criar_novo_bloco()

    #modos de escrita

    def escrever_registro_fixo(self, dados_em_bytes, bytes_uteis):

        tamanho = len(dados_em_bytes)
        self._garantir_espaco(tamanho)

        bloco_atual = self.blocos[-1]
        posicao = self.usado_por_bloco[-1]

        bloco_atual[posicao:posicao + tamanho] = dados_em_bytes

        self.usado_por_bloco[-1] += tamanho
        self.uteis_por_bloco[-1] += bytes_uteis

    def escrever_registro_variavel_sem_espalhar(self, dados_em_bytes, bytes_uteis):

        tamanho = len(dados_em_bytes)
        self._garantir_espaco(tamanho)

        bloco_atual = self.blocos[-1]
        posicao = self.usado_por_bloco[-1]

        bloco_atual[posicao:posicao + tamanho] = dados_em_bytes

        self.usado_por_bloco[-1] += tamanho
        self.uteis_por_bloco[-1] += bytes_uteis

    def escrever_registro_variavel_com_espalhar(self, dados_em_bytes, bytes_uteis):

        restante = dados_em_bytes
        bytes_uteis_restantes = bytes_uteis
        primeiro_pedaco = True

        while len(restante) > 0:
            # se não tiver bloco ou bloco estiver cheio, cria outro
            if not self.blocos or self.usado_por_bloco[-1] == self.tamanho_bloco:
                self._criar_novo_bloco()

            espaco_livre = self.tamanho_bloco - self.usado_por_bloco[-1]

            # se não tem nem espaço pro cabeçalho, cria outro bloco
            if espaco_livre == 0:
                self._criar_novo_bloco()
                espaco_livre = self.tamanho_bloco

            # 1 byte é do cabeçalho, o resto é dado
            if primeiro_pedaco and len(restante) <= espaco_livre - 1:
                cabecalho = b"\x01"  # começo e fim no mesmo bloco
            elif primeiro_pedaco:
                cabecalho = b"\x01"  # só começo
            elif len(restante) <= espaco_livre - 1:
                cabecalho = b"\x03"  # fim
            else:
                cabecalho = b"\x02"  # meio

            # quantidade de dados que cabem nesse bloco
            tamanho_pedaco = max(0, espaco_livre - 1)
            pedaco = restante[:tamanho_pedaco]
            restante = restante[tamanho_pedaco:]

            # calcula quantos bytes desse pedaço são úteis
            bytes_uteis_pedaco = min(bytes_uteis_restantes, len(pedaco))
            bytes_uteis_restantes -= bytes_uteis_pedaco

            # escreve no bloco
            posicao = self.usado_por_bloco[-1]
            self.blocos[-1][posicao:posicao + 1] = cabecalho
            self.blocos[-1][posicao + 1:posicao + 1 + len(pedaco)] = pedaco

            self.usado_por_bloco[-1] += 1 + len(pedaco)
            self.uteis_por_bloco[-1] += bytes_uteis_pedaco

            primeiro_pedaco = False


    def salvar_arquivo_dat(self, nome_arquivo):
        with open(nome_arquivo, "wb") as f:
            for bloco in self.blocos:
                f.write(bloco)

    def mostrar_relatorio(self):

        quantidade_blocos = len(self.blocos)
        capacidade_total = quantidade_blocos * self.tamanho_bloco
        bytes_uteis_totais = sum(self.uteis_por_bloco)

        if capacidade_total > 0:
            eficiencia = (bytes_uteis_totais / capacidade_total) * 100.0
        else:
            eficiencia = 0.0

        print("=" * 60)
        print("RELATÓRIO DO ARMAZENAMENTO")
        print("=" * 60)
        print(f"Tamanho do bloco (bytes): {self.tamanho_bloco}")
        print(f"Quantidade de blocos    : {quantidade_blocos}")
        print(f"Eficiência total        : {eficiencia:.2f}%")
        print()
        print("Ocupação por bloco:")
        for i, usado in enumerate(self.usado_por_bloco):
            porcentagem = (usado / self.tamanho_bloco) * 100.0
            print(f" - Bloco {i + 1}: {usado} bytes usados ({porcentagem:.1f}%)")
        print("=" * 60)


def main():

    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=100, help="quantidade de alunos")
    parser.add_argument("--block", type=int, default=512, help="tamanho do bloco em bytes")
    parser.add_argument("--mode", choices=["fixed", "var"], help="tipo de registro: fixed ou var")
    parser.add_argument("--scatter", choices=["yes", "no"], help="se var, usar espalhamento? yes/no")
    parser.add_argument("--outfile", default="alunos.dat", help="nome do arquivo .dat de saída")

    args = parser.parse_args()

    # Se o usuário não passou o modo, pergunto no teclado
    if args.mode is None:
        print("Escolha o modo de armazenamento:")
        print("1 - Registros de tamanho FIXO")
        print("2 - Registros de tamanho VARIÁVEL")
        escolha = input("Digite 1 ou 2: ").strip()
        if escolha == "1":
            args.mode = "fixed"
        else:
            args.mode = "var"

    # Se for variável e não informou scatter, pergunto também
    if args.mode == "var" and args.scatter is None:
        print("Registros variáveis:")
        print("a - Sem espalhamento (cada registro em um único bloco)")
        print("b - Com espalhamento (pode quebrar em vários blocos)")
        escolha = input("Digite a ou b: ").strip().lower()
        if escolha == "b":
            args.scatter = "yes"
        else:
            args.scatter = "no"

    # Gera os alunos
    lista_alunos = gerar_lista_de_alunos(args.n)

    # Cria o disco
    disco = DiscoSimples(args.block)

    # Grava os registros de acordo com o modo escolhido
    for aluno in lista_alunos:
        if args.mode == "fixed":
            dados, uteis = aluno.para_bytes_fixo()
            disco.escrever_registro_fixo(dados, uteis)
        else:
            dados, uteis = aluno.para_bytes_variavel()
            if args.scatter == "no":
                disco.escrever_registro_variavel_sem_espalhar(dados, uteis)
            else:
                disco.escrever_registro_variavel_com_espalhar(dados, uteis)

    # Salva o arquivo .dat
    disco.salvar_arquivo_dat(args.outfile)

    # Gera também um CSV com os alunos 
    with open("alunos.csv", "w", encoding="utf-8") as f:
        f.write("matricula;nome;cpf;curso;mae;pai;ano;ca\n")
        for a in lista_alunos:
            linha = f"{a.matricula};{a.nome};{a.cpf};{a.curso};{a.mae};{a.pai};{a.ano};{a.ca}\n"
            f.write(linha)

    # Mostra o relatório dos blocos
    disco.mostrar_relatorio()

if __name__ == "__main__":
    main()
