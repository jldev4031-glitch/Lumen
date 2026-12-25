# Lumen

Lumen é uma linguagem de programação interpretada e dinamicamente tipada, implementada em Python puro. O projeto reúne um analisador léxico, parser, interpretador de árvore e ambiente interativo, sem dependências externas.

## Início rápido

Na pasta do projeto, execute os comandos com Python 3.

```bash
# Iniciar o ambiente interativo
python main.py

# Executar código diretamente
python main.py -c 'print(1 + 2)'

# Executar um arquivo Lumen
python main.py caminho/arquivo.lum
```

No ambiente interativo, expressões são avaliadas automaticamente. Use `sair()` para encerrar.

```lumen
fn fib(n) {
    if (n < 2) { return n }
    return fib(n - 1) + fib(n - 2)
}
print(fib(10))  # 55
```

## Recursos da linguagem

- **Tipos**: números (`int`/`float`), strings, booleanos, `nil`, listas, dicionários
- **Variáveis**: `let x = 10`
- **Operadores**: aritméticos (`+ - * / % **`), comparação, lógicos (`and or not`), ternário (`? :`), atribuição composta (`+= -= *= /=`)
- **Controle de fluxo**: `if/else`, `while`, `for (x in lista)`, `for (init; cond; incr)`, `break`, `continue`
- **Funções**: primeira-classe, **closures**, parâmetros com valor padrão, recursão
- **POO**: `class`, herança (`class B < A`), `this`, `super`, construtores (`init`)
- **Erros**: `try / catch / finally`, `throw`
- **Strings com interpolação**: `"Olá, ${nome}! Total: ${a + b}"`
- **Coleções**: listas e dicionários com literais `[1, 2, 3]` e `{"a": 1}`, indexação, slicing simples
- **Biblioteca padrão embutida**: `print`, `len`, `map`, `filter`, `reduce`, `sorted`, `push`, `pop`, funções de string, módulos `math` e `random`
- **Comentários**: `# linha` e `/* bloco */`
- **REPL** interativo com histórico multi-linha e avaliação automática de expressões

## Arquitetura

O código-fonte passa por três etapas principais.

1. O lexer converte o texto em tokens.
2. O parser organiza os tokens em uma árvore de sintaxe abstrata.
3. O interpretador percorre a árvore e executa as instruções usando ambientes de escopo encadeados.

O pacote também oferece a API Python `run_source` e `run_file`.

```python
from lumen import run_source

run_source('print("Olá, Lumen!")')
```

## Estrutura

```text
├── main.py              # Interface de linha de comando
└── lumen/
    ├── __init__.py      # API pública
    ├── ast_nodes.py     # Nós da árvore sintática
    ├── builtins.py      # Funções e módulos nativos
    ├── environment.py   # Escopos
    ├── errors.py        # Erros da linguagem
    ├── interpreter.py  # Execução da árvore
    ├── lexer.py        # Análise léxica
    ├── objects.py      # Objetos em execução
    ├── parser.py       # Análise sintática
    ├── repl.py         # Ambiente interativo
    └── tokens.py       # Tipos de tokens
```

## Próximas possibilidades

- Compilação para bytecode e máquina virtual
- Importação de módulos entre arquivos
- Tipagem gradual opcional
- Geradores e depuração interativa
