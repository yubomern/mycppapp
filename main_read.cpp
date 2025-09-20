#include <iostream>

#include <string>
#include <string>






class Product  {
   
   
    public  :
	virtual ~Product() = 0 ;
	virtual void  insert_prod() = 0 ;	
	
};
/* run this program using the console pauser or add your own getch, system("pause") or input loop */

int main(int argc, char** argv) {
	
	std::string m = "hello " ;
	std::string str  = std::move (m) ;
	std::cout  << " str "  << str  << "  m " << m <<std::endl;
	return 0;
}
