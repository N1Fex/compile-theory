from src.translator.CSharpToJavaTranslator import CSharpToJavaTranslator

def assert_equal(test_name, actual, expected):

    actual_f = actual.strip()
    expected_f = expected.strip()
    for i in range(1, 10):
        actual_f = actual_f.replace(" {", "{").replace("} ", "}").replace("{ ", "{").replace(" }", "}").replace("    ", '').replace(" \n", "").replace("\n ", "").replace("; ", ";").replace("\n", "")
        expected_f = expected_f.replace(" {", "{").replace("} ", "}").replace("{ ", "{").replace(" }", "}").replace("    ", '').replace(" \n", "").replace("\n ", "").replace("; ", ";").replace("\n", "")

    if actual_f == expected_f:
        print(f"{test_name}: УСПЕШНО")
    else:
        print(f"{test_name}: ОШИБКА")
        print("   Ожидалось:")
        print(expected_f)
        print("   Получено:")
        print(actual_f)

    assert actual_f == expected_f

def test_big_class():
    csharp = """
    namespace myapp.models;

    public class Person
    {
        private int id;
        private string name;
        public string GetName()
        {
            return name;
        }
        
        public void SetName(string value)
        {
            this.name = value;
        }
        
        private int age;
        public int GetAge()
        {
            return age;
        }
        
        public void SetAge(int value)
        {
            this.age = value;
        }
        
        public Person(string name, int age)
        {
            this.name = name;
            this.age = age;
        }
        
        public void SayHello()
        {
        }
        
        public int GetId()
        {
            return id;
        }
        
    }
    """

    expected = """
    package myapp.models;

    public class Person {
    
        private int id;
        private String name;
    
        public String getName() {
            return name;
        }
    
        public void setName(String value) {
            this.name = value;
        }
    
        private int age;
    
        public int getAge() {
            return age;
        }
    
        public void setAge(int value) {
            this.age = value;
        }
    
        public Person(String name, int age) {
            this.name = name;
            this.age = age;
        }
    
        public void sayHello() {
        }
    
        public int getId() {
            return id;
        }
    }
    """
    translator = CSharpToJavaTranslator(csharp)
    java = translator.translate()
    assert_equal("Большой класс", java, expected)

def test_simple_class():
    csharp = """
    public class HelloWorld
    {
    }
    """
    expected = """
public class HelloWorld 
{
}
    """

    translator = CSharpToJavaTranslator(csharp)
    java = translator.translate()
    assert_equal("Простой класс", java, expected)


def test_properties_and_fields():
    csharp = """
    public class Person
    {
        public string Name
        {
            get { return name; }
            set { name = value; }
        }

        public int Age { get; set; }
    }
    """
    expected = """
    public class Person {
    
        private String name;
        public String getName() {
            return name;
        }

        public void setName(String value) {
            name = value;
        }

        private int age;
        public int getAge() {
            return age;
        }

        public void setAge(int value) {
            this.age = value;
        }
    }
    """

    translator = CSharpToJavaTranslator(csharp)
    java = translator.translate()
    assert_equal("Свойства → геттеры/сеттеры и поля", java, expected)


def test_methods():
    csharp = """
    public class Calculator
    {
        public int Add(int a, int b)
        {
            return a + b;
        }

        public void PrintHello()
        {
            Console.WriteLine("Hello");
        }
    }
    """
    expected = """
    public class Calculator {
        public int add(int a, int b) {
            return a + b;
        }

        public void printHello() {
            System.out.println("Hello");
        }
    }
    """

    translator = CSharpToJavaTranslator(csharp)
    java = translator.translate()
    assert_equal("Методы", java, expected)


def test_main_method():
    csharp = """
    public class Main
    {
        public static void Main(string[] args)
        {
            Console.WriteLine("Hello, World!");
        }
    }
    """
    expected = """
    public class Main {
        public static void main(String[] args) {
            System.out.println("Hello, World!");
        }
    }
    """

    translator = CSharpToJavaTranslator(csharp)
    java = translator.translate()
    assert_equal("Метод Main -> main", java, expected)

def test_with_namespace():
    csharp = """
    using System;
    namespace HelloWorldApp {
        class Geeks {
            static void Main(string[] args) {
                Console.WriteLine("Hello World!");
            }
        }
    }
    """

    expected = """
    package helloworldapp; 
    
    class Geeks {
        static void main(String[] args) {
            System.out.println("Hello World!");
        }
    }
    """

    translator = CSharpToJavaTranslator(csharp)
    java = translator.translate()
    assert_equal("Класс в namespace", java, expected)

def test_control_structures():
    csharp = """
    public class Control
    {
        public void Test(int x)
        {
            if (x > 0)
            {
                Console.WriteLine("positive");
            }
            else if (x < 0)
            {
                Console.WriteLine("negative");
            }
            else
            {
                Console.WriteLine("zero");
            }
        }
    }
    """
    expected = """
    public class Control {
        public void test(int x) {
            if (x > 0) {
                System.out.println("positive");
            } else if (x < 0) {
                System.out.println("negative");
            } else {
                System.out.println("zero");
            }
        }
    }
    """

    translator = CSharpToJavaTranslator(csharp)
    java = translator.translate()
    assert_equal("Условные операторы if-else", java, expected)


def test_loops():
    csharp = """
    public class Loops
    {
        public void Demo()
        {
            for (int i = 0; i < 10; i++)
            {
                Console.WriteLine(i);
            }

            int j = 0;
            while (j < 5)
            {
                Console.WriteLine(j);
                j++;
            }
        }
    }
    """
    expected = """
    public class Loops {
        public void demo() {
            for (int i = 0; i < 10; i++) {
                System.out.println(i);
            }

            int j = 0;
            while (j < 5) {
                System.out.println(j);
                j++;
            }
        }
    }
    """

    translator = CSharpToJavaTranslator(csharp)
    java = translator.translate()
    assert_equal("Циклы for и while", java, expected)


def test_primitive_types():
    csharp = """
    public class Types
    {
        bool flag = true;
        byte b = 1;
        char c = 'A';
        short s = 100;
        int i = 42;
        long l = 123L;
        float f = 3.14f;
        double d = 2.718;
        string text = "hello";
    }
    """
    expected = """
    public class Types 
    {
        boolean flag = true;
        byte b = 1;
        char c = 'A';
        short s = 100;
        int i = 42;
        long l = 123L;
        float f = 3.14f;
        double d = 2.718;
        String text = "hello";
    }
    """

    translator = CSharpToJavaTranslator(csharp)
    java = translator.translate()
    assert_equal("Примитивные типы", java, expected)


def test_strings_and_concatenation():
    csharp = """
    public class Strings
    {
        public void Test()
        {
            string s = "Hello" + " " + "World";
            Console.WriteLine("Value: " + 42);
        }
    }
    """
    expected = """
    public class Strings {
        public void test() {
            String s = "Hello" + " " + "World";
            System.out.println("Value: " + 42);
        }
    }
    """

    translator = CSharpToJavaTranslator(csharp)
    java = translator.translate()
    assert_equal("Строки и конкатенация", java, expected)

def test_wrong_type_operation():
    csharp = """
        public class TypesOperation
        {
            int x = 22 + "hello";
        }
        """
    expected = """
        ERROR
        """

    translator = CSharpToJavaTranslator(csharp)
    java = translator.translate()
    assert_equal("Сложение несовместимых типов", java, expected)

def test_unknown_field():
    csharp = """
        public class UnknownField
        {
            int x;

            void Test()
            {
                int y = z;
            }
        }
        """
    expected = """
        ERROR
        """

    translator = CSharpToJavaTranslator(csharp)
    java = translator.translate()
    assert_equal("Обращение к несуществующему полю класса", java, expected)


def test_boolean_arithmetic():
    csharp = """
        public class BooleanArithmetic
        {
            int x = true * 5;
        }
        """
    expected = """
        ERROR
        """

    translator = CSharpToJavaTranslator(csharp)
    java = translator.translate()
    assert_equal("Арифметическая операция с логическим типом", java, expected)


def test_wrong_methodname():
    csharp = """
        public class WrongMethod
        {
            void Print(int x)
            {
            }

            void Test()
            {
                Printsome(1);
            }
        }
        """
    expected = """
        ERROR
        """

    translator = CSharpToJavaTranslator(csharp)
    java = translator.translate()
    assert_equal("Неверное количество аргументов метода", java, expected)


def test_wrong_return_type():
    csharp = """
        public class WrongReturnType
        {
            int GetValue()
            {
                return "text";
            }
        }
        """
    expected = """
        ERROR
        """

    translator = CSharpToJavaTranslator(csharp)
    java = translator.translate()
    assert_equal("Возврат значения неверного типа", java, expected)


def test_undeclared_variable():
    csharp = """
        public class UndeclaredVariable
        {
            void Test()
            {
                x = 10;
            }
        }
        """
    expected = """
        ERROR
        """

    translator = CSharpToJavaTranslator(csharp)
    java = translator.translate()
    assert_equal("Использование необъявленной переменной", java, expected)


def test_wrong_type_assign():
    csharp = """
        public class TypesAssign
        {
            int x = "hello";
            string sss = 333.2;
        }
        """
    expected = """
        ERROR
        """

    translator = CSharpToJavaTranslator(csharp)
    java = translator.translate()
    assert_equal("Несовместимые типы", java, expected)

def test_zero_divide():
    csharp = """
        public class ZeroDivide
        {
            int y = 0;
            public void divide()
            {
                int x = 1 / y;
            }
        }
        """
    expected = """
        ERROR
        """

    translator = CSharpToJavaTranslator(csharp)
    java = translator.translate()
    assert_equal("Деление на ноль", java, expected)

def test_arrays():
    csharp = """
    public class Arrays
    {
        public void Test()
        {
            int[] numbers = new int[5];
            string[] names = {"a", "b", "c"};
            numbers[0] = 10;
        }
    }
    """
    expected = """
    public class Arrays {
        public void test() {
            int[] numbers = new int[5];
            String[] names = {"a", "b", "c"};
            numbers[0] = 10;
        }
    }
    """

    translator = CSharpToJavaTranslator(csharp)
    java = translator.translate()
    assert_equal("Массивы", java, expected)
