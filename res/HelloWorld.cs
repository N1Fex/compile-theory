using System;

public class HelloWorld
{
    private static int counter = 0;
    public static void main(string[] args)
    {
        Console.WriteLine("Привет, мир!");
        for (int i = 0; i < 10; i = i + 1)
        {
            Console.WriteLine("i = " + i);
            counter = counter + 1;
        }
        int x = 5;
        if (x > 0)
        {
            Console.WriteLine("Положительное!");
        }
        else
        {
            Console.WriteLine("Не положительное");
        }
        while (x > 0)
        {
            Console.WriteLine(x);
            x--;
        }
    }
    
}

