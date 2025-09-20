#include <iostream>
#include <fstream>
#include <sstream>
#include <string>
#include <cstdlib>

#include <map>



class FileReader  {

    private  :
    

    FileReader () =default  ;
    
    public  : 
    
    
    FileReader (const FileReader & file) = delete ;
    ~ FileReader () =default  ;
    FileReader & operator   =(const FileReader & fil) = delete  ;
    static FileReader & instance  ( ) {static FileReader file_ ;  return file_ ; }
    inline  static  std::string   getValuee( const char * filename )   {
       static  std::ifstream  in(filename) ;
       static std::map <std::string , std::string> map_ ;
        //in.open(filename) ;
        if(!in) {std::cerr << "error  open file  " <<std   ::endl  ; return "" ;}
        std::string line  ;
        while(std::getline(in, line)) {
            std::istringstream is_line(line) ;
            std::string key  ;
            std::string section ;
            if(line[0] == '#' || line.empty()) continue ;
            if(line[0]=='[')  {section = line.substr(2, line.find(']') -1) ;  map_["section"] = section ; }
            if(std::getline(is_line, key, '=')) {
                std::string value  ;
                if(std::getline(is_line, value)) {
                    map_[key] = value ;
                    return value ;
                }
            }

        } 
        return "" ;  
               
    }

    // Opens a file and stores the stream in 'in'. Returns true if successful.
    

} ; 


int main (int argc ,const char *argv[])

{

    FileReader & file = FileReader::instance() ;
    std::string value = file.getValuee("token.txt") ;
    std::cout << " value = " << value << std::endl  ;
    return  1 ;
}