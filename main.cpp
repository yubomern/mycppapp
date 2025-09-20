#include <iostream>


#include  <fstream>
#include <string>
#include <memory>
#include <cstdlib>
/* run this program using the console pauser or add your own getch, system("pause") or input loop */






class Doc {
	
	
	  public : 
	  virtual  void open() = 0 ;
	  virtual void close () = 0 ;
	  virtual ~Doc ()  =default  ;
};


class TextDoc :public Doc{
	
	
	  public  :
	  	void open() override  {
	  		 std::cout  << "open doc " << std::endl ;
	  		
		  }
		  
		  
		  void close () override{
		  	   std::cout << "close doc 0 <<" << std::endl ; 
		  }
};


class DocCreateor  {
	
	public : 
	virtual  std::shared_ptr <Doc>  createDoc  () = 0 ;
	virtual   ~ DocCreateor() =default  ;
};

class DocTextCreator  : public DocCreateor {

     std::unique<Doc>    createDoc() override  {
	       return std::make_share <Doc> () ;
	  }	
};
class A  {
	 private : 
	   A() =default  ;
	   
	 public  :
	 	A (const A &) =delete  ; 
	 	A & operator=  (const A &) =delete  ;
	    static A & instance() {
	    	 static A a  ; return a  ;
		}	
	 	
	 static  std ::  string replace_all (std::string & src , const std::string & from , const std::string &to)
	 	{
	 	   
			
			  size_t  pos  = 0  ;
			  while ((pos  = src.find(from,pos)) !=std::string ::npos) {
			  	   src.replace (pos , from.length() ,  to) ; 
			  	   pos  += to.length();
			  } 	
	 		return src  ;
		 }
	 	
};

void read_file (int i , const char  *filename)
{
   std::ifstream in (filename) ; 
   if(!in) {std::cerr << "error  open file  " <<std::endl  ; return ;}

   std::string line  ; 
   while (std::getline(in, line)) {

       std::cout  << line << std::endl; 
   }

} 
int main(int argc, char** argv) {
	 std::shared_ptr <createDoc> textcreate =  std::make_shared <TextDoc> () ;
	 std::shared_ptr <Doc> textdoc =  textcreate->createDoc() ; 
	 textdoc ->open() ;
	 textdoc->close();
	 std::cout  << "hello  world" <<  std::endl ;
	 read_file (1,"logfile.log") ;  
	return 0;
}
