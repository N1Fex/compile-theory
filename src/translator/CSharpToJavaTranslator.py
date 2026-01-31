import re

from src.translator.AST import *
from src.translator.SemanticAnalyzer import SemanticAnalyzer

class Token:
    def __init__(self, type_: str, value: str, start: int = None, end: int = None):
        self.type = type_
        self.value = value
        self.start = start      # позиция начала токена в исходном тексте
        self.end = end          # позиция конца токена
        self.line = None        # будем заполнять позже
        self.column = None

    def __repr__(self):
        return f"{self.type}('{self.value}')"

# Lexer remains mostly the same, with minor adjustments
class Lexer:
    KEYWORDS = {
        "public", "private", "protected", "internal", "static", "class", "void", "int", "bool", "short", "double", "float",
        "string", "char", "long", "byte", "object", "decimal", "true", "false", "null", "if", "else", "while", "return",
        "for", "new", "namespace", "using", "get", "set"
    }

    TOKEN_SPEC = [
        ('SKIP', r'[ \t\r\n]+'),
        ('COMMENT', r'//.*|/\*[\s\S]*?\*/'),
        ('STRING', r'"(?:[^"\\]|\\.)*"'),
        ('CHAR', r"'(?:[^'\\]|\\.)'"),
        ('NUMBER', r'\d+(?:\.\d+)?(?:[eE][+-]?\d+)?[fFdDmMlLuU]?'),
        ('ID', r'[a-zA-Z_]\w*'),
        ('OP', r'[<>]=?|==|!=|&&|\|\||\+\+|--'),
        ('SYMBOL', r'[{}();,=+\-*/![\].]'),
        ('DOT', r'\.'),
    ]

    def __init__(self, code: str):
        self.code = code
        self.lines = code.splitlines(keepends=True)
        self.tokens = []
        pos = 0

        while pos < len(code):
            matched = False
            for tok_type, pattern in self.TOKEN_SPEC:
                match = re.match(pattern, code[pos:])
                if match:
                    text = match.group(0)
                    if tok_type not in ('SKIP', 'COMMENT'):
                        value = text
                        final_type = tok_type

                        # Самое важное место!
                        if tok_type == 'ID' and value.lower() in self.KEYWORDS:
                            final_type = 'KEYWORD'

                        token = Token(final_type, value, start=pos, end=pos + len(text))
                        self.tokens.append(token)
                    pos += len(text)
                    matched = True
                    break

            if not matched:
                self._raise_error(pos, f"Неизвестный символ: '{code[pos:pos + 10]}...'")

        self.tokens.append(Token('EOF', '', start=len(code), end=len(code)))

    def get_line_col(self, pos: int) -> tuple[int, int]:
        """Возвращает (номер_строки, позиция_в_строке) начиная с 1"""
        current = 0
        for i, line in enumerate(self.lines, 1):
            line_len = len(line)
            if current + line_len > pos:
                column = pos - current + 1
                return i, column
            current += line_len
        return len(self.lines) + 1, pos - current + 1

    def _raise_error(self, pos: int, message: str):
        line_num, col = self.get_line_col(pos)
        line_text = self.lines[line_num - 1].rstrip('\n\r') if line_num <= len(self.lines) else ""

        error_msg = f"Ошибка: {message}\n"
        error_msg += f"  Строка {line_num}, столбец {col}:\n"
        error_msg += f"  {line_text}\n"
        error_msg += "  " + " " * (col - 1) + "^\n"

        raise SyntaxError(error_msg)

# Parser
class CSharpParser:
    def __init__(self, code: str):
        self.lexer = Lexer(code)
        self.tokens = self.lexer.tokens
        self.pos = 0
        self.current = self.tokens[0] if self.tokens else Token('EOF', '')
        self.current_class_name = None

    def _error(self, expected: str = None, context: str = ""):
        """
        Основной метод выброса ошибки с красивым выводом строки и позиции
        """
        tok = self.current
        pos = tok.start if tok.start is not None else len(self.lexer.code)

        line_num, col = self.lexer.get_line_col(pos)
        line_text = self.lexer.lines[line_num - 1].rstrip('\n\r') if line_num <= len(self.lexer.lines) else ""

        msg = "Синтаксическая ошибка"
        if expected:
            msg += f": ожидалось {expected}"
        if context:
            msg += f" ({context})"
        msg += f", найден '{tok.value}' (тип: {tok.type})"

        error_msg = f"{msg}\n"
        error_msg += f"  Строка {line_num}, столбец {col}\n"
        error_msg += f"  {line_text}\n"
        error_msg += "  " + " " * (col - 1) + "^\n"

        raise SyntaxError(error_msg)

    def advance(self):
        self.pos += 1
        if self.pos < len(self.tokens):
            self.current = self.tokens[self.pos]
        else:
            self.current = Token('EOF', '', start=len(self.lexer.code))

    def eat(self, type_: str = None, value: str = None, context: str = "") -> Token:
        if type_ and self.current.type != type_:
            self._error(f"токен типа '{type_}'", context)
        if value is not None and self.current.value != value:
            self._error(f"'{value}'", context)

        tok = self.current
        self.advance()
        return tok

    def parse(self) -> CompilationUnit:
        usings = []
        namespace = None
        classes = []

        while self.current.type != 'EOF':
            if self.current.value == 'using':
                usings.append(self.parse_using())
            elif self.current.value == 'namespace':
                if namespace is not None:
                    self._error("только один namespace на верхнем уровне", "множественные namespace")
                namespace = self.parse_namespace()
            elif self.current.value in ('public', 'private', 'protected', 'internal', 'class'):
                classes.append(self.parse_class_declaration())
            else:
                self._error("using, namespace или объявление класса", "начало файла")

        return CompilationUnit(usings=usings, namespace=namespace, classes=classes)

    def parse_using(self) -> UsingDirective:
        self.eat(value='using', context="директива using")

        name_parts = []
        while self.current.value != ';' and self.current.type != 'EOF':
            name_parts.append(self.current.value)
            self.advance()

        if self.current.value != ';':
            self._error("';'", "завершение using-директивы")

        self.eat(value=';')
        return UsingDirective("".join(name_parts).strip())

    def parse_namespace(self) -> NamespaceDeclaration:
        self.eat(value='namespace', context="ключевое слово namespace")

        # Собираем имя пространства имён (может быть составным: A.B.C)
        name_parts = []

        while self.current.type != 'EOF':
            if self.current.value in ('{', ';'):
                break

            if self.current.type == 'ID':
                name_parts.append(self.eat('ID').value)
            elif self.current.value == '.':
                # Пропускаем точку, но требуем после неё ещё один ID
                self.eat(value='.', context="точка в составном имени namespace")
                # Следующий токен должен быть ID (проверяем в следующей итерации)
            else:
                self._error(
                    expected="идентификатор или точка (.)",
                    context="имя пространства имён после namespace"
                )

        if not name_parts:
            self._error("хотя бы один идентификатор", "имя namespace")

        namespace_name = ".".join(name_parts)

        members = []

        if self.current.value == '{':
            self.eat(value='{', context="открывающая скобка тела namespace")
            while self.current.value != '}' and self.current.type != 'EOF':
                if self.current.value in ('class', 'public', 'private', 'protected', 'internal'):
                    members.append(self.parse_class_declaration())
                elif self.current.value == 'namespace':
                    members.append(self.parse_namespace())  # вложенный namespace
                else:
                    self.advance()  # попытка восстановления
            self.eat(value='}', context="закрывающая скобка namespace")
        elif self.current.value == ';':
            self.eat(value=';')
            # однострочный namespace — членов нет
        else:
            self._error(expected="'{' или ';'", context="после имени namespace")

        return NamespaceDeclaration(name=namespace_name, members=members)

    def parse_class_declaration(self) -> ClassDeclaration:
        modifiers = []
        while self.current.value in (
        'public', 'private', 'protected', 'internal', 'static', 'abstract'):
            modifiers.append(self.eat('KEYWORD').value)

        self.eat(value='class', context="ключевое слово class")

        name_token = self.eat('ID', context="имя класса")
        class_name = name_token.value

        self.current_class_name = class_name  # ← сохраняем здесь!

        self.eat(value='{', context="открывающая скобка тела класса")

        members = []
        while self.current.value != '}' and self.current.type != 'EOF':
            members.append(self.parse_member())

        self.eat(value='}', context="закрывающая скобка тела класса")

        self.current_class_name = None  # ← желательно сбрасывать после класса
        # (на случай вложенных классов или нескольких классов в файле)

        return ClassDeclaration(modifiers=modifiers, name=class_name, members=members)

    def parse_member(self) -> MemberDeclaration:
        modifiers = []
        while self.current.value in (
        'public', 'private', 'protected', 'internal', 'static', 'virtual', 'override', 'abstract', 'sealed',
        'readonly'):
            modifiers.append(self.eat('KEYWORD').value)

        type_or_name_token = self.eat(type_='ID' if self.current.type == 'ID' else 'KEYWORD',
                                      context="тип или имя конструктора")
        type_or_name = type_or_name_token.value
        # Это может быть конструктор, если имя совпадает с именем класса и дальше идут скобки
        is_constructor = (
                self.current_class_name and  # ← было self.class_name
                type_or_name == self.current_class_name and
                self.current.value == '('
        )

        if is_constructor:
            # Это конструктор
            name = type_or_name
            self.eat(value='(', context="параметры конструктора")
            params = self.parse_parameters()
            self.eat(value=')', context="закрывающая скобка параметров конструктора")

            self.eat(value='{', context="тело конструктора")
            body = self.parse_block()
            self.eat(value='}', context="закрывающая скобка тела конструктора")

            return ConstructorDeclaration(modifiers, name, params, body)

        # Не конструктор → обычный тип члена
        type_node = TypeNode(name=type_or_name)  # или более сложная логика, если есть массивы и т.д.

        # Теперь ждём имя члена (поля, свойства, метода)
        name_token = self.eat('ID', context="имя поля/свойства/метода после типа")
        name = name_token.value

        # Дальше обычная логика
        if self.current.value == '(':
            name = name[0].lower() + name[1:]
            self.eat(value='(')
            params = self.parse_parameters()
            self.eat(value=')')
            self.eat(value='{')
            body = self.parse_block()
            self.eat(value='}')
            return MethodDeclaration(modifiers, type_node, name, params, body)

        elif self.current.value == '{':
            return self.parse_property(modifiers, type_node, name)

        else:
            return self.parse_field(modifiers, type_node, name_token)

    def parse_type(self) -> TypeNode:
        if self.current.type not in ('KEYWORD', 'ID'):
            self._error("тип (ключевое слово или идентификатор)", "объявление типа")

        base_tok = self.eat()
        base = base_tok.value
        is_array = False

        line_num, col_num = self.lexer.get_line_col(base_tok.start)

        if self.current.value == '[':
            self.eat(value='[')
            is_array = True
            self.eat(value=']', context="закрывающая скобка для типа массива (без размера)")

        type_node = TypeNode(name=base, is_array=is_array)
        type_node.line = line_num
        type_node.column = col_num
        return type_node

    def parse_constructor(self, modifiers: list, name: str, parameters: list) -> ConstructorDeclaration:
        self.eat(value='{', context="тело конструктора")
        body = self.parse_block()
        self.eat(value='}', context="закрывающая скобка тела конструктора")
        return ConstructorDeclaration(modifiers, name, parameters, body)

    def parse_method(self, modifiers: list, return_type: TypeNode, name: str, parameters: list) -> MethodDeclaration:
        self.eat(value='{', context="тело метода")
        body = self.parse_block()
        self.eat(value='}', context="закрывающая скобка тела метода")
        return MethodDeclaration(modifiers, return_type, name, parameters, body)

    def parse_parameters(self) -> List[Parameter]:
        params = []
        while self.current.value != ')':
            p_type = self.parse_type()
            p_name_tok = self.eat('ID')
            p_name = p_name_tok.value
            line_num, col_num = self.lexer.get_line_col(p_name_tok.start)
            param = Parameter(p_type, p_name)
            param.line = line_num
            param.column = col_num
            params.append(param)
            if self.current.value == ',':
                self.eat(value=',')
        return params

    def parse_property(self, modifiers: list, type_: TypeNode, name: str):
        self.eat(value='{', context="тело свойства")

        getter = None
        setter = None

        while self.current.value in ('get', 'set'):
            acc_type = self.eat('KEYWORD').value
            acc_body = None
            is_auto = True
            if self.current.value == '{':
                self.eat(value='{')
                acc_body = self.parse_block()
                self.eat(value='}')
                is_auto = False
            elif self.current.value == ';':
                self.eat(value=';')
            else:
                self._error("тело аксессора или ';'")
            acc_decl = AccessorDeclaration(body=acc_body, is_auto=is_auto)
            if acc_type == 'get':
                getter = acc_decl
            else:
                setter = acc_decl

        self.eat(value='}', context="закрывающая скобка свойства")

        return PropertyDeclaration(modifiers, type_, name, getter, setter)

    def parse_field(self, modifiers: list, type_: TypeNode, name_token: Token):
        declarators = []
        while True:
            name = name_token.value
            initializer = None
            if self.current.value == '=':
                self.eat(value='=')
                initializer = self.parse_expression()

            line_num, col_num = self.lexer.get_line_col(name_token.start)
            decl = VariableDeclarator(name=name, initializer=initializer)
            decl.line = line_num
            decl.column = col_num
            declarators.append(decl)

            if self.current.value == ',':
                self.eat(value=',')
                name_token = self.eat('ID')
            else:
                break

        self.eat(value=';', context="завершение объявления поля")

        return FieldDeclaration(modifiers, type_, declarators)

    def parse_block(self) -> BlockStatement:
        stmts = []
        while self.current.value != '}' and self.current.type != 'EOF':
            stmts.append(self.parse_statement())
        return BlockStatement(statements=stmts)

    def parse_statement(self) -> Statement:
        if self.current.value == '{':
            self.eat(value='{')
            block = self.parse_block()
            self.eat(value='}')
            return block
        elif self.current.value == 'if':
            return self.parse_if()
        elif self.current.value == 'while':
            return self.parse_while()
        elif self.current.value == 'for':
            return self.parse_for()
        elif self.current.value == 'return':
            return self.parse_return()
        elif self.current.type in ('KEYWORD', 'ID') and self.current.value in (
        'int', 'string', 'bool', 'void', 'double', 'float', 'char', 'long', 'short', 'byte', 'object', 'decimal'):
            # Локальная переменная
            return self.parse_local_var_declaration()
        else:
            expr = self.parse_expression()
            self.eat(value=';', context="завершение выражения")
            return ExpressionStatement(expression=expr)

    def parse_if(self) -> IfStatement:
        self.eat(value='if')
        self.eat(value='(')
        cond = self.parse_expression()
        self.eat(value=')')
        then = self.parse_statement()
        else_ = None
        if self.current.value == 'else':
            self.eat(value='else')
            else_ = self.parse_statement()
        return IfStatement(condition=cond, then_branch=then, else_branch=else_)

    def parse_while(self) -> WhileStatement:
        self.eat(value='while')
        self.eat(value='(')
        cond = self.parse_expression()
        self.eat(value=')')
        body = self.parse_statement()
        return WhileStatement(condition=cond, body=body)

    def parse_for(self):
        self.eat(value='for')
        self.eat(value='(')

        # init
        if self.current.value != ';':
            if self.current.value in ('int', 'string', 'bool', 'double', 'float'):
                init = self.parse_local_var_declaration(inner=True)
            else:
                init = self.parse_expression()
        else:
            init = None
        self.eat(value=';')

        # condition
        cond = None
        if self.current.value != ';':
            cond = self.parse_expression()
        self.eat(value=';')

        # update
        update = None
        if self.current.value != ')':
            update = self.parse_expression()
        self.eat(value=')')

        body = self.parse_statement()
        return ForStatement(init, cond, update, body)

    def parse_return(self) -> ReturnStatement:
        self.eat(value='return')
        expr = None
        if self.current.value != ';':
            expr = self.parse_expression()
        self.eat(value=';')
        return ReturnStatement(expression=expr)

    def parse_local_var_declaration(self, inner: bool = False) -> LocalVariableDeclaration:
        type_ = self.parse_type()
        declarators = []
        while True:
            name_tok = self.eat('ID')
            name = name_tok.value
            initializer = None
            if self.current.value == '=':
                self.eat(value='=')
                if self.current.value == '{':
                    initializer = self.parse_primary()
                else:
                    initializer = self.parse_expression()

            line_num, col_num = self.lexer.get_line_col(name_tok.start)
            decl = VariableDeclarator(name=name, initializer=initializer)
            decl.line = line_num
            decl.column = col_num
            declarators.append(decl)

            if self.current.value == ',':
                self.eat(value=',')
            else:
                break

        if not inner:
            self.eat(value=';', context="завершение локального объявления")

        return LocalVariableDeclaration(type=type_, declarators=declarators)

    def parse_expression(self) -> Expression:
        return self.parse_assignment_expression()

    def parse_assignment_expression(self) -> Expression:
        expr = self.parse_conditional_expression()
        if self.current.value in ('=', '+=', '-=', '*=', '/=', '%='):
            op = self.eat().value
            right = self.parse_assignment_expression()
            pos_tok = self.current  # Используем позицию оператора
            line_num, col_num = self.lexer.get_line_col(pos_tok.start)
            assign_expr = AssignmentExpression(left=expr, operator=op, right=right)
            assign_expr.line = line_num
            assign_expr.column = col_num
            return assign_expr
        return expr

    def parse_conditional_expression(self) -> Expression:
        expr = self.parse_logical_or_expression()
        if self.current.value == '?':
            self.eat(value='?')
            then = self.parse_expression()
            self.eat(value=':')
            else_ = self.parse_conditional_expression()
            # Позиция для условного выражения - позиция '?'
            pos_tok = self.tokens[self.pos - 1]  # предыдущий токен был '?'
            line_num, col_num = self.lexer.get_line_col(pos_tok.start)
            cond_expr = ConditionalExpression(condition=expr, then_branch=then, else_branch=else_)
            cond_expr.line = line_num
            cond_expr.column = col_num
            return cond_expr
        return expr

    def parse_logical_or_expression(self) -> Expression:
        expr = self.parse_logical_and_expression()
        while self.current.value == '||':
            op = self.eat().value
            right = self.parse_logical_and_expression()
            pos_tok = self.current
            line_num, col_num = self.lexer.get_line_col(pos_tok.start)
            expr = BinaryExpression(left=expr, operator=op, right=right)
            expr.line = line_num
            expr.column = col_num
        return expr

    def parse_logical_and_expression(self) -> Expression:
        expr = self.parse_equality_expression()
        while self.current.value == '&&':
            op = self.eat().value
            right = self.parse_equality_expression()
            pos_tok = self.current
            line_num, col_num = self.lexer.get_line_col(pos_tok.start)
            expr = BinaryExpression(left=expr, operator=op, right=right)
            expr.line = line_num
            expr.column = col_num
        return expr

    def parse_equality_expression(self) -> Expression:
        expr = self.parse_relational_expression()
        while self.current.value in ('==', '!='):
            op = self.eat().value
            right = self.parse_relational_expression()
            pos_tok = self.current
            line_num, col_num = self.lexer.get_line_col(pos_tok.start)
            expr = BinaryExpression(left=expr, operator=op, right=right)
            expr.line = line_num
            expr.column = col_num
        return expr

    def parse_relational_expression(self) -> Expression:
        expr = self.parse_additive_expression()
        while self.current.value in ('<', '>', '<=', '>='):
            op = self.eat().value
            right = self.parse_additive_expression()
            pos_tok = self.current
            line_num, col_num = self.lexer.get_line_col(pos_tok.start)
            expr = BinaryExpression(left=expr, operator=op, right=right)
            expr.line = line_num
            expr.column = col_num
        return expr

    def parse_additive_expression(self) -> Expression:
        expr = self.parse_multiplicative_expression()
        while self.current.value in ('+', '-'):
            op = self.eat().value
            right = self.parse_multiplicative_expression()
            pos_tok = self.current
            line_num, col_num = self.lexer.get_line_col(pos_tok.start)
            expr = BinaryExpression(left=expr, operator=op, right=right)
            expr.line = line_num
            expr.column = col_num
        return expr

    def parse_multiplicative_expression(self) -> Expression:
        expr = self.parse_unary_expression()
        while self.current.value in ('*', '/', '%'):
            op = self.eat().value
            right = self.parse_unary_expression()
            pos_tok = self.current
            line_num, col_num = self.lexer.get_line_col(pos_tok.start)
            expr = BinaryExpression(left=expr, operator=op, right=right)
            expr.line = line_num
            expr.column = col_num
        return expr

    def parse_unary_expression(self) -> Expression:
        if self.current.value in ('+', '-', '!'):
            op = self.eat().value
            operand = self.parse_unary_expression()
            pos_tok = self.tokens[self.pos - 1]  # опертор был предыдущим
            line_num, col_num = self.lexer.get_line_col(pos_tok.start)
            unary = UnaryExpression(operator=op, operand=operand)
            unary.line = line_num
            unary.column = col_num
            return unary
        elif self.current.value in ('++', '--'):
            op = self.eat().value
            operand = self.parse_unary_expression()
            pos_tok = self.tokens[self.pos - 1]
            line_num, col_num = self.lexer.get_line_col(pos_tok.start)
            unary = UnaryExpression(operator=op, operand=operand)
            unary.line = line_num
            unary.column = col_num
            return unary
        return self.parse_postfix_expression()

    def parse_postfix_expression(self) -> Expression:
        expr = self.parse_primary()
        while True:
            if self.current.value == '.':
                self.eat(value='.')
                name_tok = self.eat('ID')
                name = name_tok.value
                line_num, col_num = self.lexer.get_line_col(name_tok.start)
                expr = MemberAccessExpression(target=expr, name=name)
                expr.line = line_num
                expr.column = col_num
            elif self.current.value == '(':
                self.eat(value='(')
                args = []
                if self.current.value != ')':
                    while True:
                        args.append(self.parse_expression())
                        if self.current.value == ',':
                            self.eat(value=',')
                        else:
                            break
                self.eat(value=')')
                pos_tok = self.tokens[self.pos - 1]  # позиция ')'
                line_num, col_num = self.lexer.get_line_col(pos_tok.start)
                expr = InvocationExpression(target=expr, arguments=args)
                expr.line = line_num
                expr.column = col_num
            elif self.current.value == '[':
                self.eat(value='[')
                index = self.parse_expression()
                self.eat(value=']')
                pos_tok = self.tokens[self.pos - 1]
                line_num, col_num = self.lexer.get_line_col(pos_tok.start)
                expr = ElementAccessExpression(target=expr, index=index)
                expr.line = line_num
                expr.column = col_num
            elif self.current.value in ('++', '--'):
                op = self.eat().value
                line_num, col_num = self.lexer.get_line_col(self.tokens[self.pos - 1].start)
                expr = UnaryExpression(operator=op, operand=expr, is_postfix=True)
                expr.line = line_num
                expr.column = col_num
            else:
                break
        return expr

    def parse_primary(self) -> Expression:
        tok = self.current
        if tok.type == 'NUMBER':
            value = self.eat('NUMBER').value
            line_num, col_num = self.lexer.get_line_col(tok.start)
            expr = LiteralExpression(value=value, literal_type='number')
            expr.line = line_num
            expr.column = col_num
            return expr
        elif tok.type == 'STRING':
            value = self.eat('STRING').value
            line_num, col_num = self.lexer.get_line_col(tok.start)
            expr = LiteralExpression(value=value, literal_type='string')
            expr.line = line_num
            expr.column = col_num
            return expr
        elif tok.type == 'CHAR':
            value = self.eat('CHAR').value
            line_num, col_num = self.lexer.get_line_col(tok.start)
            expr = LiteralExpression(value=value, literal_type='char')
            expr.line = line_num
            expr.column = col_num
            return expr
        elif tok.value in ('true', 'false'):
            value = self.eat('KEYWORD').value
            line_num, col_num = self.lexer.get_line_col(tok.start)
            expr = LiteralExpression(value=value, literal_type='bool')
            expr.line = line_num
            expr.column = col_num
            return expr
        elif tok.value == 'null':
            value = self.eat('KEYWORD').value
            line_num, col_num = self.lexer.get_line_col(tok.start)
            expr = LiteralExpression(value=value, literal_type='null')
            expr.line = line_num
            expr.column = col_num
            return expr
        elif tok.value == '{':
            self.eat(value='{')
            elements = []
            if self.current.value != '}':
                while True:
                    elements.append(self.parse_expression())
                    if self.current.value == ',':
                        self.eat(value=',')
                    else:
                        break
            self.eat(value='}')
            return ArrayInitializerExpression(elements)
        elif tok.value == '(':
            self.eat(value='(')
            expr = self.parse_expression()
            self.eat(value=')')
            return expr
        elif tok.type == 'ID':
            name_tok = self.eat('ID')
            name = name_tok.value
            line_num, col_num = self.lexer.get_line_col(name_tok.start)
            expr = IdentifierExpression(name=name)
            expr.line = line_num
            expr.column = col_num
            return expr
        elif tok.value == 'new':
            self.eat(value='new')
            pos_tok = tok  # позиция 'new'
            line_num, col_num = self.lexer.get_line_col(pos_tok.start)

            if self.current.type not in ('KEYWORD', 'ID'):
                self._error("имя типа после new")

            base_tok = self.eat()
            base = base_tok.value
            element_type = TypeNode(name=base)

            if self.current.value == '(':
                # new Class(args)
                self.eat(value='(')
                args = []
                if self.current.value != ')':
                    while True:
                        args.append(self.parse_expression())
                        if self.current.value == ',':
                            self.eat(value=',')
                        else:
                            break
                self.eat(value=')')
                new_expr = NewObjectExpression(type=element_type, arguments=args)
                new_expr.line = line_num
                new_expr.column = col_num
                return new_expr

            elif self.current.value == '[':
                self.eat(value='[')
                if self.current.value == ']':
                    self.eat(value=']')
                    # new type[] {init}
                    if self.current.value != '{':
                        self._error("'{') после [] для инициализатора массива")
                    self.eat(value='{')
                    elements = []
                    if self.current.value != '}':
                        while True:
                            elements.append(self.parse_expression())
                            if self.current.value == ',':
                                self.eat(value=',')
                            else:
                                break
                    self.eat(value='}')
                    new_array_expr = NewArrayInitExpression(element_type=element_type, elements=elements)
                    new_array_expr.line = line_num
                    new_array_expr.column = col_num
                    return new_array_expr
                else:
                    # new type[ size ]
                    size = self.parse_expression()
                    self.eat(value=']')
                    array_creation_expr = ArrayCreationExpression(element_type=element_type, size=size)
                    array_creation_expr.line = line_num
                    array_creation_expr.column = col_num
                    return array_creation_expr

            else:
                self._error("'(' для создания объекта или '[' для массива после типа")

        self._error(expected="литерал, идентификатор, '(', 'new', унарный оператор...")

# Java Code Generator
class JavaCodeGenerator:
    def __init__(self):
        self.output = []
        self.indent_level = 0
        self.java_imports = set()
        self.package = None
        self.class_name = None

    def generate(self, ast: CompilationUnit) -> str:
        self.visit(ast)
        result = []
        if self.package:
            result.append(f"package {self.package};")
            result.append("")
        if self.java_imports:
            for imp in sorted(self.java_imports):
                result.append(f"import {imp};")
            result.append("")
        result.extend(self.output)
        return "\n".join(result) + "\n"

    def visit(self, node: Node):
        method_name = f"visit_{node.__class__.__name__}"
        if hasattr(self, method_name):
            getattr(self, method_name)(node)
        else:
            raise ValueError(f"No visit method for {node.__class__.__name__}")

    def emit(self, line: str = ""):
        self.output.append("  " * self.indent_level + line)

    def visit_CompilationUnit(self, unit: CompilationUnit):
        for using in unit.usings:
            self.visit(using)
        if unit.namespace:
            self.package = unit.namespace.name.lower()
            for member in unit.namespace.members:
                self.visit(member)
        for cls in unit.classes:
            self.visit(cls)

    def visit_UsingDirective(self, using: UsingDirective):
        mapping = {
            "System": None,  # java.lang
            "System.Collections.Generic": "java.util.*",
            "System.IO": "java.io.*",
            "System.Threading": None,  # java.lang.Thread
        }
        java_imp = mapping.get(using.name, f"/* TODO: {using.name} */")
        if java_imp:
            self.java_imports.add(java_imp)

    def visit_NamespaceDeclaration(self, ns: NamespaceDeclaration):
        self.package = ns.name.lower()
        for member in ns.members:
            self.visit(member)

    def visit_ClassDeclaration(self, cls: ClassDeclaration):
        self.class_name = cls.name
        access = next((m for m in cls.modifiers if m in ('public', 'private', 'protected')), '')
        if 'internal' in cls.modifiers:
            access = ''
        mods = ' '.join([m for m in cls.modifiers if m != 'internal'])
        line = f"{mods} class {cls.name}" if mods else f"class {cls.name}"
        self.emit(line.strip())
        self.emit("{")
        self.indent_level += 1
        for member in cls.members:
            self.visit(member)
        self.indent_level -= 1
        self.emit("}")
        self.emit("")

    def visit_FieldDeclaration(self, field: FieldDeclaration):
        java_type = self.to_java_type(field.type)
        mods = ' '.join(field.modifiers)
        decls = []
        for decl in field.declarators:
            init_str = ""
            if decl.initializer:
                init_str = f" = {self.expr_to_str(decl.initializer)}"
            decls.append(f"{decl.name}{init_str}")
        line = f"{mods} {java_type} {', '.join(decls)};" if mods else f"{java_type} {', '.join(decls)};"
        self.emit(line.strip())

    def visit_PropertyDeclaration(self, prop: PropertyDeclaration):
        java_type = self.to_java_type(prop.type)
        field_name = prop.name[0].lower() + prop.name[1:]
        mods = ' '.join(prop.modifiers)
        is_static = 'static' in prop.modifiers
        field_mods = 'private' + (' static' if is_static else '')
        self.emit(f"{field_mods} {java_type} {field_name};")
        self.emit("")
        # Getter
        if prop.getter:
            getter_mods = mods
            self.emit(f"{getter_mods} {java_type} get{prop.name}() {{")
            self.indent_level += 1
            if prop.getter.is_auto:
                self.emit(f"return {field_name};")
            else:
                self.visit(prop.getter.body)
            self.indent_level -= 1
            self.emit("}")
            self.emit("")
        # Setter
        if prop.setter:
            setter_mods = mods
            param_name = 'value'
            self.emit(f"{setter_mods} void set{prop.name}({java_type} {param_name}) {{")
            self.indent_level += 1
            if prop.setter.is_auto:
                self.emit(f"this.{field_name} = {param_name};")
            else:
                self.visit(prop.setter.body)
            self.indent_level -= 1
            self.emit("}")
            self.emit("")

    def visit_MethodDeclaration(self, method: MethodDeclaration):
        java_type = self.to_java_type(method.return_type)
        mods = ' '.join(method.modifiers)
        params_str = ', '.join([f"{self.to_java_type(p.type)} {p.name}" for p in method.parameters])
        name = method.name
        if name == 'Main':
            name = 'main'
        line = f"{mods} {java_type} {name}({params_str}) {{"
        self.emit(line.strip())
        self.indent_level += 1
        if method.body:
            self.visit(method.body)
        self.indent_level -= 1
        self.emit("}")
        self.emit("")

    def visit_ConstructorDeclaration(self, ctor: ConstructorDeclaration):
        mods = ' '.join(ctor.modifiers)
        params_str = ', '.join([f"{self.to_java_type(p.type)} {p.name}" for p in ctor.parameters])
        line = f"{mods} {ctor.name}({params_str}) {{"
        self.emit(line.strip())
        self.indent_level += 1
        self.visit(ctor.body)
        self.indent_level -= 1
        self.emit("}")
        self.emit("")

    def visit_BlockStatement(self, block: BlockStatement):
        for stmt in block.statements:
            self.visit(stmt)

    def visit_ExpressionStatement(self, stmt: ExpressionStatement):
        self.emit(f"{self.expr_to_str(stmt.expression)};")

    def visit_ReturnStatement(self, stmt: ReturnStatement):
        if stmt.expression:
            self.emit(f"return {self.expr_to_str(stmt.expression)};")
        else:
            self.emit("return;")

    def visit_IfStatement(self, stmt: IfStatement):
        self.emit(f"if ({self.expr_to_str(stmt.condition)}) {{")
        self.indent_level += 1
        self.visit(stmt.then_branch)
        self.indent_level -= 1
        self.emit("}")

        if stmt.else_branch:
            if isinstance(stmt.else_branch, IfStatement):
                # else if
                self.output[-1] += " else  "
                self.visit_IfStatement(stmt.else_branch)
            else:
                # обычный else
                self.emit("else {")
                self.indent_level += 1
                self.visit(stmt.else_branch)
                self.indent_level -= 1
                self.emit("}")

    def visit_WhileStatement(self, stmt: WhileStatement):
        self.emit(f"while ({self.expr_to_str(stmt.condition)}) {{")
        self.indent_level += 1
        self.visit(stmt.body)
        self.indent_level -= 1
        self.emit("}")

    def visit_ForStatement(self, stmt: ForStatement):
        init_str = ""
        if isinstance(stmt.initializer, LocalVariableDeclaration):
            type_ = self.to_java_type(stmt.initializer.type)
            decls = [f"{d.name} = {self.expr_to_str(d.initializer)}" if d.initializer else d.name for d in stmt.initializer.declarators]
            init_str = f"{type_} {', '.join(decls)}"
        elif stmt.initializer:
            init_str = self.expr_to_str(stmt.initializer)
        cond_str = self.expr_to_str(stmt.condition) if stmt.condition else ""
        update_str = self.expr_to_str(stmt.update) if stmt.update else ""
        self.emit(f"for ({init_str}; {cond_str}; {update_str}) {{")
        self.indent_level += 1
        self.visit(stmt.body)
        self.indent_level -= 1
        self.emit("}")

    def visit_LocalVariableDeclaration(self, decl: LocalVariableDeclaration):
        java_type = self.to_java_type(decl.type)
        decls = []
        for d in decl.declarators:
            init = f" = {self.expr_to_str(d.initializer)}" if d.initializer else ""
            decls.append(f"{d.name}{init}")
        self.emit(f"{java_type} {', '.join(decls)};")

    def expr_to_str(self, expr: Expression) -> str:
        if isinstance(expr, LiteralExpression):
            return expr.value
        elif isinstance(expr, IdentifierExpression):
            return expr.name
        elif isinstance(expr, MemberAccessExpression):
            return f"{self.expr_to_str(expr.target)}.{expr.name}"
        elif isinstance(expr, ArrayCreationExpression):
            return f"new {self.to_java_type(expr.element_type)}[{self.expr_to_str(expr.size)}]"

        elif isinstance(expr, NewArrayInitExpression):
            elements_str = ", ".join(self.expr_to_str(e) for e in expr.elements)
            return f"new {self.to_java_type(expr.element_type)}[]{{{elements_str}}}"

        elif isinstance(expr, InvocationExpression):
            args = [self.expr_to_str(arg) for arg in expr.arguments]
            target_str = self.expr_to_str(expr.target)
            if target_str == "Console.WriteLine":
                return f"System.out.println({', '.join(args)})"
            return f"{target_str}({', '.join(args)})"
        elif isinstance(expr, BinaryExpression):
            return f"{self.expr_to_str(expr.left)} {expr.operator} {self.expr_to_str(expr.right)}"
        elif isinstance(expr, AssignmentExpression):
            return f"{self.expr_to_str(expr.left)} {expr.operator} {self.expr_to_str(expr.right)}"
        elif isinstance(expr, UnaryExpression):
            if expr.is_postfix:
                return f"{self.expr_to_str(expr.operand)}{expr.operator}"
            else:
                return f"{expr.operator}{self.expr_to_str(expr.operand)}"
        elif isinstance(expr, NewArrayInitExpression):
            elements_str = ", ".join(self.expr_to_str(e) for e in expr.elements)
            type_str = self.to_java_type(expr.element_type)
            return f"new {type_str}[]{{{elements_str}}}"
        elif isinstance(expr, ElementAccessExpression):
            return f"{self.expr_to_str(expr.target)}[{self.expr_to_str(expr.index)}]"
        elif isinstance(expr, ArrayInitializerExpression):
            elems = ", ".join(self.expr_to_str(e) for e in expr.elements)
            return f"{{{elems}}}"
        else:
            return "/* TODO: expr */"

    def to_java_type(self, type_: TypeNode) -> str:
        mapping = {
            "int": "int",
            "bool": "boolean",
            "string": "String",
            "void": "void",
            "char": "char",
            "double": "double",
            "float": "float",
            "long": "long",
            "short": "short",
            "byte": "byte",
            "object": "Object",
            "decimal": "BigDecimal",
        }
        base = mapping.get(type_.name.lower(), type_.name)
        if type_.is_array:
            base += "[]"
        if base == "decimal":
            self.java_imports.add("java.math.BigDecimal")
        return base

# Main Translator Class
class CSharpToJavaTranslator:
    def __init__(self, code: str):
        self.code = code

    def translate(self) -> str:
        parser = CSharpParser(self.code)
        ast = parser.parse()

        semantic = SemanticAnalyzer()
        semantic.analyze(ast)

        if semantic.errors:
            result = ""
            for e in semantic.errors:
                result += e
            raise RuntimeError("Semantic error:", result)

        generator = JavaCodeGenerator()
        return generator.generate(ast)