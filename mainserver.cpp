#include <iostream>
#include <string>
/* run this program using the console pauser or add your own getch, system("pause") or input loop */


void saymsg( const std::string & &msg) {
	std::cout <<  "hello  "  << msg << std::endl ;
  }

void saymsg(const std::string &msg){
	
	std::cout <<  "hi  "  << msg << std::endl ;
}


int main(int argc, char** argv) {
	
	
	std::cout << "hello  world" <<std::endl; ;
	return 0;
}
