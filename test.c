#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <errno.h>
 
#include <ctype.h>
 
 
 
int main ()
{
 
 
    const char *cmd=  "azAert11";
    char  * cmdnew = NULL  ;
 
    int s_size  = strlen(cmd) ;
 
    cmdnew = (char *) malloc(sizeof(char ) * s_size);
 
 
    int j= 0 ;
   
 
    for(;j<s_size ; j++) {
 
        if(isalpha(cmd[j]) && islower(cmd[j]))
             
            cmdnew [j] =  cmd[j] - 32 ;  
           
       
        else cmdnew[j]   =  cmd[j];
    }
    cmdnew[j] = '\0';
 
    printf(" old string %s  new string is  %s" ,  cmd , cmdnew);
    return 1 ;
}