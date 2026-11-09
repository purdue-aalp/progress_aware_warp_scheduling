#include "common.h"
#include <string>

generic_operand_type decode_generic_operand_from(const std::string& str) {
    if (str == "GSB0") return GSB0;
    if (str == "GSB1") return GSB1;
    if (str == "GSB2") return GSB2;
    if (str == "GSB3") return GSB3;
    if (str == "GSB4") return GSB4;
    if (str == "GSB5") return GSB5;
    if (str == "GSB6") return GSB6;
    if (str == "GSB7") return GSB7;
    if (str == "GSB8") return GSB8;
    
    // Default case - could throw an exception or return a default value
    // For now, returning the first enum value as default
    return GSB0;
} 

std::string 
encode_generic_operand_to_string(generic_operand_type generic_operand){
    switch(generic_operand){
        case GSB0: return "GSB0";
        case GSB1: return "GSB1";
        case GSB2: return "GSB2";
        case GSB3: return "GSB3";
        case GSB4: return "GSB4";
        case GSB5: return "GSB5";
        case GSB6: return "GSB6";
        case GSB7: return "GSB7";
        case GSB8: return "GSB8";
        default: return "UNKNOWN";
    }
}