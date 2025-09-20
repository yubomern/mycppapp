#include <iostream>
#include <fstream>
#include <string>






void read_file (int i  ,const char *filename)
{
   std::ifstream in (filename) ; 
   if(!in) {std::cerr << "error  open file  " <<std::endl  ; return ;}

   std::string line  ; 
   while (std::getline(in, line)) {

       std::cout  << line << std::endl; 
   }

} 

int main (int argc , const  char *argv[])
{

    read_file(1,"logfile.log");

    return 1 ;
}