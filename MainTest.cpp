#include <iostream>
#include <regex>



class App {

    private :
    App():sal(0)  {};
    int sal ;

    public  :
    App(int sal) :  sal(sal) {};

    static App &  instance_( int v){
        static App  app(v) ;
        return app ;

    }
    static App & getInstance(){
        static App app ;
        return  app ;
    }
    friend void display(App app) ; 


};

void display(App app)  {

    std::cout << app.sal << std::endl;

}
int main (int argc ,  const char *argv[])
{

    return 1;
}