from typing import Dict, Optional, List, Union
from src.translator.AST import *

class SemanticError(Exception):
    def __init__(self, message: str, node: Optional[Node] = None):
        self.message = message
        self.node = node
        super().__init__(message)

class Symbol:
    def __init__(self, name: str, type_node: TypeNode, kind: str,
                 is_static: bool = False, is_const: bool = False, value: Optional[str] = None):
        self.name = name
        self.type = type_node
        self.kind = kind
        self.is_static = is_static
        self.is_const = is_const
        self.value = value

class Scope:
    def __init__(self, parent: Optional['Scope'] = None):
        self.parent = parent
        self.symbols: Dict[str, Symbol] = {}
        self.constant_values: Dict[str, str] = {}

    def define(self, name: str, symbol: Symbol):
        if name in self.symbols:
            raise SemanticError(f"Повторное объявление '{name}' в текущей области видимости")
        self.symbols[name] = symbol

    def lookup(self, name: str) -> Optional[Symbol]:
        if name in self.symbols:
            return self.symbols[name]
        if self.parent:
            return self.parent.lookup(name)
        return None

class SemanticAnalyzer:
    def __init__(self):
        self.errors: List[str] = []
        self.current_scope: Scope = Scope()
        self.current_class: Optional[ClassDeclaration] = None
        self.current_method_return_type: Optional[TypeNode] = None
        self.in_constructor = False
        self.in_static_context = False

    def visit(self, node: Node):
        method_name = f"visit_{node.__class__.__name__}"
        visitor = getattr(self, method_name, self.generic_visit)
        return visitor(node)

    def generic_visit(self, node: Node):
        for field in vars(node).values():
            if isinstance(field, Node):
                self.visit(field)
            elif isinstance(field, list):
                for item in field:
                    if isinstance(item, Node):
                        self.visit(item)

    def report(self, msg: str, node: Optional[Node] = None):
        if node is not None and node.line is not None:
            line_info = f" (строка {node.line}"
            if node.column is not None:
                line_info += f", столбец {node.column}"
            line_info += ")"
            full_msg = f"{msg}{line_info}"
        else:
            full_msg = msg

        self.errors.append(full_msg)
        print(f"SEMANTIC ERROR: {full_msg}")

    def visit_CompilationUnit(self, node: CompilationUnit):
        for cls in node.classes:
            self.visit(cls)

    def visit_ClassDeclaration(self, node: ClassDeclaration):
        self.current_class = node

        class_scope = Scope(self.current_scope)
        self.current_scope = class_scope

        for member in node.members:
            if isinstance(member, FieldDeclaration):
                self.visit_FieldDeclaration(member, is_class_member=True)
            elif isinstance(member, PropertyDeclaration):
                pass
            elif isinstance(member, MethodDeclaration):
                self.visit_MethodDeclaration(member, register=True)
            elif isinstance(member, ConstructorDeclaration):
                self.visit_ConstructorDeclaration(member, register=True)

        for member in node.members:
            if isinstance(member, (MethodDeclaration, ConstructorDeclaration)):
                self.visit(member)

        self.current_scope = class_scope.parent
        self.current_class = None

    def visit_FieldDeclaration(self, node: FieldDeclaration, is_class_member: bool = False):
        for decl in node.declarators:
            name = decl.name

            sym = Symbol(
                name=name,
                type_node=node.type,
                kind="field" if is_class_member else "variable",
                is_static="static" in node.modifiers,
                is_const="const" in node.modifiers
            )
            try:
                self.current_scope.define(name, sym)
            except SemanticError as e:
                self.report(f"Повторное объявление поля/переменной '{name}'", node)

            if decl.initializer:
                init_type = self.infer_type(decl.initializer)
                if not self.types_compatible(node.type, init_type):
                    self.report(
                        f"Несовместимый тип инициализатора для '{name}': "
                        f"ожидался {node.type.name}, получен {init_type.name if init_type else 'неизвестный'}",
                        decl
                    )

                const_val = self.evaluate_constant(decl.initializer)
                if const_val is not None:
                    self.current_scope.constant_values[name] = const_val
                    if sym.is_const:
                        sym.value = const_val

    def visit_MethodDeclaration(self, node: MethodDeclaration, register: bool = False):
        if register:
            sym = Symbol(
                name=node.name,
                type_node=node.return_type,
                kind="method",
                is_static="static" in node.modifiers
            )
            try:
                self.current_scope.define(node.name, sym)
            except SemanticError:
                self.report(f"Повторное объявление метода '{node.name}' (перегрузки пока не поддерживаются)", node)
            return

        method_scope = Scope(self.current_scope)
        self.current_scope = method_scope
        self.current_method_return_type = node.return_type
        self.in_static_context = "static" in node.modifiers

        for param in node.parameters:
            sym = Symbol(param.name, param.type, "parameter")
            try:
                self.current_scope.define(param.name, sym)
            except SemanticError:
                self.report(f"Повторное имя параметра '{param.name}'", param)

        if node.body:
            self.visit(node.body)

        self.current_scope = method_scope.parent
        self.current_method_return_type = None
        self.in_static_context = False

    def visit_ConstructorDeclaration(self, node: ConstructorDeclaration, register: bool = False):
        if register:
            sym = Symbol(node.name, None, "constructor")
            self.current_scope.define(node.name, sym)
            return

        ctor_scope = Scope(self.current_scope)
        self.current_scope = ctor_scope
        self.in_constructor = True
        self.in_static_context = "static" in node.modifiers

        for param in node.parameters:
            sym = Symbol(param.name, param.type, "parameter")
            self.current_scope.define(param.name, sym)

        if node.body:
            self.visit(node.body)

        self.current_scope = ctor_scope.parent
        self.in_constructor = False
        self.in_static_context = False

    def visit_BlockStatement(self, node: BlockStatement):
        block_scope = Scope(self.current_scope)
        self.current_scope = block_scope

        for stmt in node.statements:
            self.visit(stmt)

        self.current_scope = block_scope.parent

    def visit_LocalVariableDeclaration(self, node: LocalVariableDeclaration):
        for decl in node.declarators:
            sym = Symbol(decl.name, node.type, "variable")
            try:
                self.current_scope.define(decl.name, sym)
            except SemanticError as e:
                self.report(f"Повторное объявление переменной '{decl.name}' в текущем блоке", node)

            if decl.initializer:
                init_type = self.infer_type(decl.initializer)
                if not self.types_compatible(node.type, init_type):
                    self.report(
                        f"Несовместимый тип при инициализации '{decl.name}': "
                        f"ожидался {node.type.name}, получен {init_type.name if init_type else '?'}",
                        decl
                    )

                const_val = self.evaluate_constant(decl.initializer)
                if const_val is not None:
                    self.current_scope.constant_values[decl.name] = const_val

    def visit_ExpressionStatement(self, stmt: ExpressionStatement):
        self.infer_type(stmt.expression)

        if isinstance(stmt.expression, AssignmentExpression):
            assign = stmt.expression
            if isinstance(assign.left, IdentifierExpression):
                name = assign.left.name
                defining_scope = self.get_defining_scope(name)
                if defining_scope:
                    const_val = self.evaluate_constant(assign.right)
                    if const_val is not None:
                        defining_scope.constant_values[name] = const_val
                    else:
                        defining_scope.constant_values.pop(name, None)

    def get_defining_scope(self, name: str) -> Optional[Scope]:
        scope = self.current_scope
        while scope:
            if name in scope.symbols:
                return scope
            scope = scope.parent
        return None

    def visit_ReturnStatement(self, node: ReturnStatement):
        if self.current_method_return_type is None and not self.in_constructor:
            self.report("return вне метода", node)
            return

        if self.in_constructor:
            if node.expression is not None:
                self.report("Конструктор не должен возвращать значение", node)
            return

        expected = self.current_method_return_type

        if node.expression is None:
            if expected.name.lower() != "void":
                self.report(f"Ожидался возврат значения типа {expected.name}, получен void", node)
        else:
            actual = self.infer_type(node.expression)
            if not self.types_compatible(expected, actual):
                self.report(
                    f"Несовместимый тип возвращаемого значения: ожидался {expected.name}, получен {actual.name if actual else '?'}",
                    node
                )

    def infer_type(self, expr: Expression) -> Optional[TypeNode]:
        """Пытается определить тип выражения. Возвращает None если не удалось."""
        if isinstance(expr, LiteralExpression):
            t = expr.literal_type
            if t == "number":
                if '.' in expr.value:
                    return TypeNode("double")
                return TypeNode("int")
            elif t == "string":
                return TypeNode("string")
            elif t == "bool":
                return TypeNode("bool")
            elif t == "char":
                return TypeNode("char")
            elif t == "null":
                return TypeNode("object")
            return None
        if isinstance(expr, NewObjectExpression):
            if expr.type.is_array:
                return TypeNode(expr.type.name, is_array=True)

            return expr.type

        if isinstance(expr, IdentifierExpression):
            if expr.name == "this":
                if self.in_static_context:
                    self.report("Нельзя использовать 'this' в статическом контексте", expr)
                    return None
                if self.current_class is None:
                    self.report("'this' вне класса", expr)
                    return None
                return TypeNode(self.current_class.name)
            sym = self.current_scope.lookup(expr.name)
            if sym is None:
                if expr.name == "Console":
                    return TypeNode("Console")
                self.report(f"Необъявленная переменная/поле '{expr.name}'", expr)
                return None
            return sym.type

        if isinstance(expr, ArrayCreationExpression):
            size_type = self.infer_type(expr.size)
            if size_type and size_type.name != "int":
                self.report("Размер массива должен быть типа int", expr)
            return TypeNode(expr.element_type.name, is_array=True)

        if isinstance(expr, BinaryExpression):

            left_t  = self.infer_type(expr.left)
            right_t = self.infer_type(expr.right)

            if expr.operator in ('+', '-', '*', '/', '%'):
                if (self.is_numeric_type(left_t) and not self.is_numeric_type(right_t)) or \
                   (not self.is_numeric_type(left_t) and self.is_numeric_type(right_t)):
                    self.report(f"Оператор {expr.operator} не может выполнить операцию между числом и не числом", expr)

                if expr.operator == '/':
                    const_val = self.evaluate_constant(expr.right)
                    if const_val is not None:
                        try:
                            if float(const_val) == 0:
                                self.report("Деление на ноль", expr)
                        except ValueError:
                            pass

                if "double" in (left_t.name if left_t else "", right_t.name if right_t else ""):
                    return TypeNode("double")
                if self.is_numeric_type(left_t) and self.is_numeric_type(right_t):
                    return TypeNode("int")
                return TypeNode("string")

            if expr.operator in ('==', '!=', '<', '>', '<=', '>='):
                return TypeNode("bool")

            if expr.operator in ('&&', '||'):
                if left_t and left_t.name != "bool" or right_t and right_t.name != "bool":
                    self.report(f"Операторы {expr.operator} требуют bool", expr)
                return TypeNode("bool")

            return None

        if isinstance(expr, AssignmentExpression):
            left_t = self.infer_type(expr.left)
            right_t = self.infer_type(expr.right)
            if left_t and right_t and not self.types_compatible(left_t, right_t):
                self.report(f"Несовместимые типы в присваивании: {left_t.name} ← {right_t.name}", expr)
            return left_t

        if isinstance(expr, NewArrayInitExpression):
            return TypeNode(expr.element_type.name, is_array=True)

        if isinstance(expr, ArrayInitializerExpression):
            if not expr.elements:
                return None

            first_type = self.infer_type(expr.elements[0])

            for el in expr.elements[1:]:
                t = self.infer_type(el)
                if not self.types_compatible(first_type, t):
                    self.report(
                        f"Несовместимые типы в инициализаторе массива: "
                        f"{first_type.name} и {t.name if t else '?'}",
                        el
                    )

            return TypeNode(first_type.name, is_array=True)
        if isinstance(expr, ElementAccessExpression):
            target_type = self.infer_type(expr.target)

            if not target_type or not target_type.is_array:
                self.report("Индексирование не массива", expr)
                return None

            index_type = self.infer_type(expr.index)
            if index_type and index_type.name != "int":
                self.report("Индекс массива должен быть int", expr)

            return TypeNode(target_type.name)

        if isinstance(expr, MemberAccessExpression):
            target_type = self.infer_type(expr.target)
            if target_type is None:
                return None
            if target_type.name == self.current_class.name if self.current_class else False:
                sym = self.current_scope.lookup(expr.name)
                if sym is None:
                    self.report(f"Неизвестный член '{expr.name}' в классе {target_type.name}", expr)
                    return None
                return sym.type
            return None

        if isinstance(expr, InvocationExpression):
            if isinstance(expr.target, IdentifierExpression):
                sym = self.current_scope.lookup(expr.target.name)
                if sym is None:
                    self.report(f"Неизвестный метод '{expr.target.name}'", expr)
                    return None
                if sym.kind != "method":
                    self.report(f"'{expr.target.name}' не является методом", expr)
                    return None
                for arg in expr.arguments:
                    self.infer_type(arg)
                return sym.type
            elif isinstance(expr.target, MemberAccessExpression):
                if isinstance(expr.target.target, IdentifierExpression) and \
                   expr.target.target.name == "Console" and \
                   expr.target.name == "WriteLine":
                    if len(expr.arguments) != 1:
                        self.report("Console.WriteLine ожидает ровно 1 аргумент", expr)
                    else:
                        arg_type = self.infer_type(expr.arguments[0])
                    return TypeNode("void")
                else:
                    target_type = self.infer_type(expr.target.target)
                    if target_type and target_type.name == self.current_class.name if self.current_class else False:
                        sym = self.current_scope.lookup(expr.target.name)
                        if sym is None:
                            self.report(f"Неизвестный метод '{expr.target.name}' в классе {target_type.name}", expr)
                            return None
                        if sym.kind != "method":
                            self.report(f"'{expr.target.name}' не является методом", expr)
                            return None
                        for arg in expr.arguments:
                            self.infer_type(arg)
                        return sym.type
                    else:
                        for arg in expr.arguments:
                            self.infer_type(arg)
                        return TypeNode("void")
            else:
                self.report("Вызов с неподдерживаемым target", expr)
                return None

        return None

    def evaluate_constant(self, expr: Expression) -> Optional[str]:
        if isinstance(expr, LiteralExpression):
            return expr.value
        elif isinstance(expr, IdentifierExpression):
            sym = self.current_scope.lookup(expr.name)
            if sym and sym.value is not None:
                return sym.value
            scope = self.current_scope
            while scope:
                if expr.name in scope.constant_values:
                    return scope.constant_values[expr.name]
                scope = scope.parent
            return None
        elif isinstance(expr, UnaryExpression):
            if expr.operator == '-':
                sub_val = self.evaluate_constant(expr.operand)
                if sub_val is not None:
                    try:
                        return str(-float(sub_val))
                    except ValueError:
                        pass
        return None

    def is_numeric_type(self, t: Optional[TypeNode]) -> bool:
        if not t:
            return False
        return t.name in ("int", "long", "short", "byte", "float", "double", "decimal")

    def types_compatible(self, expected: TypeNode, actual: Optional[TypeNode]) -> bool:
        if actual is None:
            return False

        if expected.is_array or actual.is_array:
            return (
                    expected.is_array and
                    actual.is_array and
                    expected.name == actual.name
            )
        e = expected.name.lower()
        a = actual.name.lower()

        if e == a:
            return True
        if e == "object":
            return True

        if a == "int" and e in ("byte", "short", "char"):
            return True

        if e == "double" and a in ("byte", "short", "int", "long", "float", "char"):
            return True
        if e == "float" and a in ("byte", "short", "int", "long", "char", "double"):
            return True
        if e == "long" and a in ("byte", "short", "int", "char"):
            return True
        if e == "int" and a in ("byte", "short", "char"):
            return True

        return False

    def analyze(self, ast: Node) -> List[str]:
        self.errors.clear()
        try:
            self.visit(ast)
        except SemanticError as e:
            self.report(str(e), e.node)
        return self.errors