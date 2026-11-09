#include "trace_io.h"
#include "barrier_config.h"
#include <iostream>
#include <string>
#include <stdexcept>
#include <sstream>
#include <vector>
#include <map>
#include <set>

void printUsage(const char* programName) {
    std::cout << "Usage: " << programName << " <input_file> <output_file> [--compress|--no-compress]\n";
    std::cout << "\n";
    std::cout << "Arguments:\n";
    std::cout << "  input_file      Input trace file with control codes (from control_bit_tool)\n";
    std::cout << "  output_file     Output file path\n";
    std::cout << "  --compress      Force compression of output file\n";
    std::cout << "  --no-compress   Force no compression of output file\n";
    std::cout << "\n";
    std::cout << "Note: If no compression option is specified, output compression\n";
    std::cout << "      will match input compression (compressed input = compressed output)\n";
    std::cout << "\n";
    std::cout << "Examples:\n";
    std::cout << "  " << programName << " input.txt output.txt          # Plain text to plain text\n";
    std::cout << "  " << programName << " input.xz output.txt           # Decompress to plain text\n";
    std::cout << "  " << programName << " input.xz output.xz            # Keep compressed (default)\n";
    std::cout << "  " << programName << " input.txt output.xz --compress # Force compression\n";
    std::cout << "  " << programName << " input.xz output.txt --no-compress # Force decompression\n";
}

// Global containers
std::map<int, std::set<std::string>> barrierPoints = createBarrierPoints_null();
std::map<int, std::pair<int, int>> warpBarrierConfig = createWarpBarrierConfig_null();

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
    
    if (tokens[0].empty() || tokens[0].find_first_not_of("0123456789abcdefABCDEF") != std::string::npos) {
      return false;
    }
    
    return true;
}

// Helper function to check if a PC is a barrier point for the current warp
bool isBarrierPoint(const std::string& pc, int warpId) {
    auto it = barrierPoints.find(warpId);
    if (it != barrierPoints.end()) {
        return it->second.find(pc) != it->second.end();
    }
    return false;
}

// Helper function to process instruction line with pre-calculated suffix sum
std::string processInstructionLineWithSuffixSum(const std::string& line, int suffixSumValue, int warpId, int barrierCounter) {
    std::vector<std::string> tokens;
    split(line, tokens);
    
    // Check if we have enough tokens (at least 5 for the control codes)
    if (tokens.size() < 5) {
        // Not enough tokens, return original line
        return line;
    }
    
    // Extract PC value for barrier point checking
    std::string pc = tokens[0];
    bool isBarrier = isBarrierPoint(pc, warpId);
    
    // Reconstruct the line without the last 5 tokens (control codes)
    std::ostringstream result;
    for (size_t i = 0; i < tokens.size() - 5; ++i) {
        if (i > 0) result << " ";
        result << tokens[i];
    }
    
    // Append the barrier counter and suffix sum
    if(isBarrier) {
        result << " !" << barrierCounter;
    } else {
        result << " |" << barrierCounter;
    }
    
    // Append the suffix sum
    result << " " << suffixSumValue;
    
    return result.str();
}

// Helper function to calculate suffix sum
std::vector<int> calculateSuffixSum(const std::vector<int>& values) {
    std::vector<int> suffixSum(values.size());
    int sum = 0;
    for (int i = values.size() - 1; i >= 0; --i) {
        sum += values[i];
        suffixSum[i] = sum;
    }
    return suffixSum;
}

int main(int argc, char* argv[]) {
    if (argc < 3 || argc > 4) {
        printUsage(argv[0]);
        return 1;
    }
    
    std::string inputFile = argv[1];
    std::string outputFile = argv[2];
    bool compress = false;
    bool forceCompress = false;
    bool forceNoCompress = false;
    
    if (argc == 4) {
        std::string option = argv[3];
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
        
        std::cout << "Processing trace file with suffix sum transformation..." << std::endl;
        
        std::string line;
        size_t lineCount = 0;
        size_t instructionCount = 0;
        size_t transformedCount = 0;
        int currentWarpId = 0; // Track current warp ID
        std::map<int, int> warpBarrierCounters; // Track barrier counters for each warp
        
        // Track instructions in current group for suffix sum calculation
        struct GroupInstruction {
            std::string originalLine;
            int stallCycles;
            int barrierCounter;
        };
        std::vector<GroupInstruction> currentGroup; // Buffer for current group
        int currentGroupBarrierCounter = 0; // Barrier counter for current group
        
        // Function to process and output a complete group
        auto processGroup = [&](std::vector<GroupInstruction>& group) {
            if (group.empty()) return;
            
            // Extract stall cycles for suffix sum calculation
            std::vector<int> stallCycles;
            for (const auto& instr : group) {
                stallCycles.push_back(instr.stallCycles);
            }
            
            // Calculate suffix sum
            std::vector<int> suffixSum = calculateSuffixSum(stallCycles);
            
            // Process each instruction in the group
            for (size_t i = 0; i < group.size(); ++i) {
                std::string processedLine = processInstructionLineWithSuffixSum(
                    group[i].originalLine, suffixSum[i], currentWarpId, group[i].barrierCounter);
                if (!writer.writeLine(processedLine)) {
                    std::cerr << "Error: Failed to write buffered instruction" << std::endl;
                    return;
                }
                transformedCount++;
            }
            
            // Clear the group
            group.clear();
        };
        
        while (reader.readLine(line)) {
            // Check if this is a warp line to update current warp ID
            if (line.find("warp =") != std::string::npos 
                    || line.find("thread block =") != std::string::npos
                    || line.find("insts =") != std::string::npos
                    || line.find("END_TB") != std::string::npos) {
                // Process any remaining group before switching warps
                processGroup(currentGroup);
            }

            if (line.find("warp =") != std::string::npos) {
                // Extract warp ID from line like "warp = 5"
                std::vector<std::string> tokens;
                split(line, tokens);
                for (size_t i = 0; i < tokens.size(); ++i) {
                    if (tokens[i] == "=" && i + 1 < tokens.size()) {
                        try {
                            currentWarpId = std::stoi(tokens[i + 1]);
                            // Initialize barrier counter with custom initial value for this warp
                            if (warpBarrierConfig.find(currentWarpId) != warpBarrierConfig.end()) {
                                warpBarrierCounters[currentWarpId] = warpBarrierConfig[currentWarpId].first;
                            } else {
                                warpBarrierCounters[currentWarpId] = 0; // Default fallback
                            }
                            // Clear current group data
                            currentGroup.clear();
                            currentGroupBarrierCounter = warpBarrierCounters[currentWarpId];
                            std::cout << "Switched to warp " << currentWarpId 
                                      << " (initial barrier counter: " << warpBarrierCounters[currentWarpId] << ")" << std::endl;
                        } catch (const std::exception&) {
                            // If we can't parse the warp ID, keep the current one
                        }
                        break;
                    }
                }
                
                // Write the warp line
                if (!writer.writeLine(line)) {
                    std::cerr << "Error: Failed to write line " << (lineCount + 1) << std::endl;
                    return 1;
                }
                lineCount++;
                continue;
            }
            
            // Check if this is an instruction line
            if (isInstructionLine(line)) {
                instructionCount++;
                
                // Extract stall cycles and check if this starts a new group
                std::vector<std::string> tokens;
                split(line, tokens);
                
                if (tokens.size() >= 5) {
                    // Try to extract the last 5 tokens as control codes
                    std::vector<int> controlCodes;
                    bool allNumeric = true;
                    
                    for (int i = tokens.size() - 1; i >= 0 && controlCodes.size() < 5; --i) {
                        try {
                            int value = std::stoi(tokens[i]);
                            controlCodes.insert(controlCodes.begin(), value);
                        } catch (const std::exception&) {
                            allNumeric = false;
                            break;
                        }
                    }
                    
                    if (controlCodes.size() == 5 && allNumeric) {
                        int stallCycles = controlCodes[0];
                        std::string pc = tokens[0];
                        bool isBarrier = isBarrierPoint(pc, currentWarpId);
                        
                        // If this is a barrier point, process the current group and start a new one
                        if (isBarrier) {
                            // Process the current group before starting a new one
                            processGroup(currentGroup);
                            // Increment barrier counter with custom step for this warp
                            if (warpBarrierConfig.find(currentWarpId) != warpBarrierConfig.end()) {
                                warpBarrierCounters[currentWarpId] += warpBarrierConfig[currentWarpId].second;
                            } else {
                                warpBarrierCounters[currentWarpId]++; // Default increment by 1
                            }
                            // Start new group with this barrier instruction
                            currentGroupBarrierCounter = warpBarrierCounters[currentWarpId];
                            currentGroup.push_back({line, stallCycles, currentGroupBarrierCounter});
                        } else {
                            // Check if we're starting a new group (barrier counter changed)
                            if (warpBarrierCounters[currentWarpId] != currentGroupBarrierCounter) {
                                // Process the previous group
                                processGroup(currentGroup);
                                // Start new group
                                currentGroupBarrierCounter = warpBarrierCounters[currentWarpId];
                            }
                            // Add to current group
                            currentGroup.push_back({line, stallCycles, currentGroupBarrierCounter});
                        }
                        
                        continue; // Don't write this line yet, it's buffered
                    }
                }
            }
            
            // Write non-instruction lines immediately
            if (!writer.writeLine(line)) {
                std::cerr << "Error: Failed to write line " << (lineCount + 1) << std::endl;
                return 1;
            }
            lineCount++;
            
            // Progress indicator every 10000 lines
            if (lineCount % 10000 == 0) {
                std::cout << "Processed " << lineCount << " lines, " 
                          << instructionCount << " instructions, "
                          << transformedCount << " transformed, "
                          << "current warp: " << currentWarpId << " (barriers: " << warpBarrierCounters[currentWarpId] << ")..." << std::endl;
            }
        }
        
        // Process any remaining group at the end
        processGroup(currentGroup);
        
        std::cout << "Successfully processed " << lineCount << " lines from '" 
                  << inputFile << "' to '" << outputFile << "'" << std::endl;
        std::cout << "Total instructions processed: " << instructionCount << std::endl;
        std::cout << "Instructions transformed: " << transformedCount << std::endl;
        
        return 0;
        
    } catch (const std::exception& e) {
        std::cerr << "Error: " << e.what() << std::endl;
        return 1;
    }
} 