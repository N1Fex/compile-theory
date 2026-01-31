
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

    public void SayHello() {
    }

    public int GetId() {
        return id;
    }

}
