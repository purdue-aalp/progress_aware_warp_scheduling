#include "trace_io.h"
#include "cuda_sass/cuda_sass_backend.h"
#include <iostream>
#include <string>
#include <stdexcept>
#include <sstream>
#include <vector>

void printUsage(const char* programName) {
    std::cout << "Usage: " << programName << " <input_file> <output_file> <cuda_elf_file> [--compress|--no-compress]\n";
    std::cout << "\n";
    std::cout << "Arguments:\n";
    std::cout << "  input_file      Input trace file (plain text, .xz, or .lzma)\n";
    std::cout << "  output_file     Output file path\n";
    std::cout << "  cuda_elf_file   CUDA ELF file (.cubin) for control code lookup\n";
    std::cout << "  --compress      Force compression of output file\n";
    std::cout << "  --no-compress   Force no compression of output file\n";
    std::cout << "\n";
    std::cout << "Note: If no compression option is specified, output compression\n";
    std::cout << "      will match input compression (compressed input = compressed output)\n";
    std::cout << "\n";
    std::cout << "Examples:\n";
    std::cout << "  " << programName << " input.txt output.txt kernel.cubin          # Plain text to plain text\n";
    std::cout << "  " << programName << " input.xz output.txt kernel.cubin           # Decompress to plain text\n";
    std::cout << "  " << programName << " input.xz output.xz kernel.cubin            # Keep compressed (default)\n";
    std::cout << "  " << programName << " input.txt output.xz kernel.cubin --compress # Force compression\n";
    std::cout << "  " << programName << " input.xz output.txt kernel.cubin --no-compress # Force decompression\n";
}

// Helper function to split a string by delimiter
void split(const std::string &str, std::vector<std::string> &cont, char delimi = ' ') {
    std::stringstream ss(str);
    std::string token;
    while (std::getline(ss, token, delimi)) {
        if (!token.empty()) {
            cont.push_back(token);
        }
    }
}

// Helper function to extract kernel name from trace file header
std::string extractKernelName(const std::string& line) {
    if (line.find("-kernel name =") != std::string::npos) {
        size_t equal_pos = line.find('=');
        if (equal_pos != std::string::npos) {
            std::string kernel_name = line.substr(equal_pos + 1);
            // Remove leading/trailing whitespace
            kernel_name.erase(0, kernel_name.find_first_not_of(" \t"));
            kernel_name.erase(kernel_name.find_last_not_of(" \t") + 1);
            return kernel_name;
        }
    }
    return "";
}

// Helper function to check if a line is an instruction line (not a header or metadata)
bool isInstructionLine(const std::string& line) {
    // Skip empty lines, comments, and metadata lines
    if (line.empty() || line[0] == '#' || line[0] == '-') {
        return false;
    }
    
    // Skip thread block and warp metadata lines
    if (line.find("thread block =") != std::string::npos ||
        line.find("warp =") != std::string::npos ||
        line.find("insts =") != std::string::npos) {
        return false;
    }
    
    // Check if line contains instruction data (should have hex PC and mask)
    std::vector<std::string> tokens;
    split(line, tokens);
    
    // Basic check: instruction lines should have at least PC and mask
    if (tokens.size() < 2) {
        return false;
    }
    
    // Check if first token looks like a hex PC (should be a hex number)
    // Check if tokens[0] is a valid hex number (only 0-9, a-f, A-F)
    if (tokens[0].empty() || tokens[0].find_first_not_of("0123456789abcdefABCDEF") != std::string::npos) {
        return false;
    }
    
    return true;
}

// Helper function to append control codes to an instruction line
std::string appendControlCodes(const std::string& line, const SASSControlCodes& control_codes) {
    std::ostringstream result;
    result << line << " " 
           << static_cast<int>(control_codes.stall_cycles) << " "
           << static_cast<int>(control_codes.yield_bit) << " "
           << static_cast<int>(control_codes.write_barrier) << " "
           << static_cast<int>(control_codes.read_barrier) << " "
           << static_cast<int>(control_codes.wait_mask);
    return result.str();
}

int main(int argc, char* argv[]) {
    if (argc < 4 || argc > 5) {
        printUsage(argv[0]);
        return 1;
    }
    
    std::string inputFile = argv[1];
    std::string outputFile = argv[2];
    std::string cudaElfFile = argv[3];
    bool compress = false;
    bool forceCompress = false;
    bool forceNoCompress = false;
    
    if (argc == 5) {
        std::string option = argv[4];
        if (option == "--compress") {
            forceCompress = true;
        } else if (option == "--no-compress") {
            forceNoCompress = true;
        } else {
            std::cerr << "Error: Unknown option '" << option << "'\n";
            printUsage(argv[0]);
            return 1;
        }
    }
    
    try {
        // Load and parse CUDA ELF file
        std::cout << "Loading CUDA ELF file: " << cudaElfFile << std::endl;
        CUDASASSBackend sassBackend;
        if (!sassBackend.loadFile(cudaElfFile)) {
            std::cerr << "Error: Failed to load CUDA ELF file: " << cudaElfFile << std::endl;
            return 1;
        }
        
        sassBackend.parseAndDecode();
        const auto& kernels = sassBackend.getKernels();
        
        if (kernels.empty()) {
            std::cerr << "Warning: No CUDA kernels found in ELF file" << std::endl;
        } else {
            std::cout << "Found " << kernels.size() << " kernels in ELF file" << std::endl;
            // for (const auto& kernel_pair : kernels) {
            //     std::cout << "  - " << kernel_pair.first << " (" << kernel_pair.second.instructions.size() << " instructions)" << std::endl;
            // }
        }
        
        std::cout << "Opening input file: " << inputFile << std::endl;
        FileReader reader(inputFile);
        
        if (!reader.isOpen()) {
            std::cerr << "Error: Failed to open input file: " << inputFile << std::endl;
            return 1;
        }
        
        // Determine compression based on input and command line options
        if (forceCompress) {
            compress = true;
        } else if (forceNoCompress) {
            compress = false;
        } else {
            // Auto-detect: if input is compressed, output should be compressed by default
            compress = reader.isInputCompressed();
        }
        
        std::cout << "Creating output file: " << outputFile << std::endl;
        if (compress) {
            std::cout << "Output will be compressed" << std::endl;
        } else {
            std::cout << "Output will be plain text" << std::endl;
        }
        
        FileWriter writer(outputFile, compress);
        
        if (!writer.isOpen()) {
            std::cerr << "Error: Failed to create output file: " << outputFile << std::endl;
            return 1;
        }
        
        std::cout << "Processing trace file with control code lookup..." << std::endl;
        
        std::string line;
        size_t lineCount = 0;
        std::string currentKernelName = "";
        size_t instructionCount = 0;
        size_t controlCodeMatches = 0;
        
        while (reader.readLine(line)) {
            std::string outputLine = line;
            
            // Extract kernel name from header
            if (line.find("-kernel name =") != std::string::npos) {
                currentKernelName = extractKernelName(line);
                std::cout << "Processing kernel: " << currentKernelName << std::endl;
            }
            
            // Check if this is an instruction line
            if (isInstructionLine(line)) {
                instructionCount++;
                
                // Look up control codes for this kernel and instruction
                SASSControlCodes control_codes(0, 0, 0, 0, 0); // Default to zeros
                
                if (!currentKernelName.empty() && kernels.find(currentKernelName) != kernels.end()) {
                    const KernelInfo& kernel = kernels.at(currentKernelName);
                    
                    // Extract PC from the instruction line (first token is hex PC)
                    std::vector<std::string> tokens;
                    split(line, tokens);
                    if (!tokens.empty()) {
                        // Convert hex PC to decimal and divide by 16 to get instruction index
                        uint64_t pc_value = std::stoull(tokens[0], nullptr, 16);
                        uint64_t instruction_index = pc_value / 16;
                        
                        if (instruction_index < kernel.instructions.size()) {
                            control_codes = kernel.instructions[instruction_index].control_codes;
                            controlCodeMatches++;
                        }
                    
                        // Special cases: UTCHMMA: 4 cycles
                        if (line.find("UTCHMMA") != std::string::npos) {
                            control_codes.stall_cycles = 4;
                        }
                    }
                }
                
                // Append control codes to the line
                outputLine = appendControlCodes(line, control_codes);
            }
            
            if (!writer.writeLine(outputLine)) {
                std::cerr << "Error: Failed to write line " << (lineCount + 1) << std::endl;
                return 1;
            }
            lineCount++;
            
            // Progress indicator every 10000 lines
            if (lineCount % 10000 == 0) {
                std::cout << "Processed " << lineCount << " lines, " 
                          << instructionCount << " instructions, "
                          << controlCodeMatches << " control code matches..." << std::endl;
            }
        }
        
        std::cout << "Successfully processed " << lineCount << " lines from '" 
                  << inputFile << "' to '" << outputFile << "'" << std::endl;
        std::cout << "Total instructions processed: " << instructionCount << std::endl;
        std::cout << "Control code matches: " << controlCodeMatches << std::endl;
        
        return 0;
        
    } catch (const std::exception& e) {
        std::cerr << "Error: " << e.what() << std::endl;
        return 1;
    }
} 