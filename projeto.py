import array

# Códigos ANSI para cores
RED = "\033[91m"
GREEN = "\033[92m"
RESET = "\033[0m"

# -------------------------------
# CONFIGURAÇÕES
# -------------------------------

NUM_BLOCKS = 32
DATA_BITS = 16
POINTER_BITS = 16
NULL_PTR = 0xFFFF  # indicador de fim de lista

# Disco: cada bloco tem 2 palavras (dados + ponteiro)
disk = array.array('H', [0] * (NUM_BLOCKS * 2))

# Tabela de diretório: nome -> índice do primeiro bloco
file_table: dict[str, int] = {}

# Lista encadeada de blocos livres
free_head = 0  # índice do primeiro bloco livre
free_size = NUM_BLOCKS

# Inicializa a lista de blocos livres
for i in range(NUM_BLOCKS):
    ptr = i + 1 if i < NUM_BLOCKS - 1 else NULL_PTR
    disk[i * 2] = 0  # dado vazio
    disk[i * 2 + 1] = ptr  # ponteiro para próximo bloco livre

# -------------------------------
# GERENCIAMENTO DE BLOCOS
# -------------------------------


def write_block(index, data, ptr):
    disk[index * 2] = data
    disk[index * 2 + 1] = ptr


def read_block(index):
    return disk[index * 2], disk[index * 2 + 1]


def allocate_block():
    """Remove o primeiro bloco da lista livre e retorna seu índice."""
    global free_head, free_size
    if free_head == NULL_PTR:
        raise Exception("Memória insuficiente!")
    idx = free_head
    _, next_free = read_block(idx)
    free_head = next_free
    free_size -= 1
    write_block(idx, 0, NULL_PTR)  # isola bloco
    return idx


def free_block_chain(start_idx):
    """Devolve uma cadeia de blocos para a lista livre."""
    global free_head, free_size
    if start_idx == NULL_PTR:
        return
    # encontra o último da cadeia
    cur = start_idx
    count = 1
    while True:
        _, nxt = read_block(cur)
        if nxt == NULL_PTR:
            break
        cur = nxt
        count += 1
    # conecta ao início da lista livre
    write_block(cur, 0, free_head)
    free_head = start_idx
    free_size += count


# -------------------------------
# OPERAÇÕES DE ARQUIVO
# -------------------------------


def create_file(name, content):
    if len(name) > 4:
        print(f"{RED}Erro{RESET}: nome '{name}' maior que 4 caracteres.")
        return
    if name in file_table:
        print(f"{RED}Erro{RESET}: arquivo '{name}' já existe.")
        return

    L = len(content)
    if free_size < L:
        print(
            f"{RED}Memória insuficiente para criar '{name}'{RESET} (tamanho {L})."
        )
        return

    # aloca blocos e escreve caracteres
    first_block = allocate_block()
    current = first_block
    file_table[name] = first_block

    for i, ch in enumerate(content):
        write_block(current, ord(ch), NULL_PTR)
        if i < L - 1:
            next_block = allocate_block()
            write_block(current, ord(ch), next_block)
            current = next_block
    print(f"{GREEN}Arquivo '{name}' criado com sucesso.{RESET}")


def read_file(name):
    if name not in file_table:
        print(f"{RED}Arquivo '{name}' não existe.{RESET}")
        return
    idx = file_table[name]
    result = ""
    while idx != NULL_PTR:
        data, ptr = read_block(idx)
        result += chr(data)
        idx = ptr
    print(f"Conteúdo de '{name}': {result}")


def delete_file(name):
    if name not in file_table:
        print(f"{RED}Arquivo '{name}' não existe.{RESET}")
        return
    start_idx = file_table.pop(name)
    free_block_chain(start_idx)
    print(f"{GREEN}Arquivo '{name}' excluído com sucesso.{RESET}")


# -------------------------------
# FUNÇÕES DE IMPRESSÃO
# -------------------------------


def show_disk():
    print("\nDISCO (índice: [dado | ptr | arquivo | status])")
    for i in range(NUM_BLOCKS):
        data, ptr = read_block(i)
        ch = chr(data) if data != 0 else ' '
        owner = block_owner(i)
        status = f"{GREEN}livre{RESET}" if is_block_free(
            i) else f"{RED}ocupado{RESET}"
        print(
            f"{i:02d}: [ {ch:2} | {ptr if ptr != NULL_PTR else -1:2} ] {status.rjust(20)} | {owner}"
        )
    print()


def is_block_free(index):
    """Verifica se o bloco está livre (pertence à lista de blocos livres)."""
    cur = free_head
    while cur != NULL_PTR:
        if cur == index:
            return True
        _, cur = read_block(cur)
    return False


def block_owner(index):
    for name, start in file_table.items():
        cur = start
        while cur != NULL_PTR:
            if cur == index:
                return name
            _, cur = read_block(cur)
    return "--"


def show_directory():
    print("\nDiretório de arquivos:")
    for name, start in file_table.items():
        print(f"{name} -> início: {start}")
    print(f"Espaço livre: {free_size} blocos, head: {free_head}\n")


# -------------------------------
# DEMONSTRAÇÃO
# -------------------------------

arquivos = {
    "f1": "Pernambuco",
    "f2": "São Paulo",
    "f3": "Alagoas",
    "f4": "Santa Catarina",
}

# cria arquivos f1, f2, f3
for name in ["f1", "f2", "f3"]:
    create_file(name, arquivos[name])
    show_disk()
    show_directory()

# tenta criar f4 (deve falhar inicialmente)
create_file("f4", arquivos["f4"])

# remove f2
delete_file("f2")
show_disk()
show_directory()

# tenta criar f4 novamente (deve ter sucesso)
create_file("f4", arquivos["f4"])
show_disk()
show_directory()

# lê arquivos
read_file("f1")
read_file("f3")
read_file("f4")
