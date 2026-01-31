# AST.py with added line and column to Node as per instructions
from dataclasses import dataclass
from typing import List, Optional, Union

@dataclass(kw_only=True)
class Node:
    line: Optional[int] = None
    column: Optional[int] = None

@dataclass
class CompilationUnit(Node):
    usings: List['UsingDirective']
    namespace: Optional['NamespaceDeclaration']
    classes: List['ClassDeclaration']

@dataclass
class UsingDirective(Node):
    name: str

@dataclass
class NamespaceDeclaration(Node):
    name: str
    members: List[Union['ClassDeclaration', 'NamespaceDeclaration']]

@dataclass
class ClassDeclaration(Node):
    modifiers: List[str]
    name: str
    members: List['MemberDeclaration']

@dataclass
class MemberDeclaration(Node):
    pass

@dataclass
class FieldDeclaration(MemberDeclaration):
    modifiers: List[str]
    type: 'TypeNode'
    declarators: List['VariableDeclarator']

@dataclass
class PropertyDeclaration(MemberDeclaration):
    modifiers: List[str]
    type: 'TypeNode'
    name: str
    getter: Optional['AccessorDeclaration']
    setter: Optional['AccessorDeclaration']

@dataclass
class AccessorDeclaration(Node):
    body: Optional['BlockStatement']
    is_auto: bool = False

@dataclass
class MethodDeclaration(MemberDeclaration):
    modifiers: List[str]
    return_type: 'TypeNode'
    name: str
    parameters: List['Parameter']
    body: Optional['BlockStatement']

@dataclass
class ConstructorDeclaration(MemberDeclaration):
    modifiers: List[str]
    name: str
    parameters: List['Parameter']
    body: 'BlockStatement'

@dataclass
class Parameter(Node):
    type: 'TypeNode'
    name: str

@dataclass
class TypeNode(Node):
    name: str
    is_array: bool = False

@dataclass
class VariableDeclarator(Node):
    name: str
    initializer: Optional['Expression']

@dataclass
class Expression(Node):
    pass

@dataclass
class LiteralExpression(Expression):
    value: str
    literal_type: str  # 'string', 'char', 'number', 'bool', 'null'

@dataclass
class IdentifierExpression(Expression):
    name: str

@dataclass
class MemberAccessExpression(Expression):
    target: Expression
    name: str

@dataclass
class InvocationExpression(Expression):
    target: Expression
    arguments: List[Expression]

@dataclass
class BinaryExpression(Expression):
    left: Expression
    operator: str
    right: Expression

@dataclass
class UnaryExpression(Expression):
    operator: str
    operand: Expression
    is_postfix: bool = False

@dataclass
class ArrayCreationExpression(Expression):
    element_type: TypeNode
    size: Expression

@dataclass
class ElementAccessExpression(Expression):
    target: Expression
    index: Expression

@dataclass
class ArrayInitializerExpression(Expression):
    elements: List[Expression]

@dataclass
class AssignmentExpression(Expression):
    left: Expression
    operator: str
    right: Expression

@dataclass
class Statement(Node):
    pass

@dataclass
class BlockStatement(Statement):
    statements: List[Statement]

@dataclass
class ExpressionStatement(Statement):
    expression: Expression

@dataclass
class ReturnStatement(Statement):
    expression: Optional[Expression]

@dataclass
class IfStatement(Statement):
    condition: Expression
    then_branch: Statement
    else_branch: Optional[Statement]

@dataclass
class WhileStatement(Statement):
    condition: Expression
    body: Statement

@dataclass
class ForStatement(Statement):
    initializer: Optional[Union['LocalVariableDeclaration', Expression]]
    condition: Optional[Expression]
    update: Optional[Expression]
    body: Statement

@dataclass
class LocalVariableDeclaration(Statement):
    type: TypeNode
    declarators: List[VariableDeclarator]

@dataclass
class NewObjectExpression(Expression):
    type: TypeNode
    arguments: List[Expression]

@dataclass
class NewArrayInitExpression(Expression):
    element_type: TypeNode
    elements: List[Expression]

@dataclass
class ConditionalExpression(Expression):
    condition: Expression
    then_branch: Expression
    else_branch: Expression