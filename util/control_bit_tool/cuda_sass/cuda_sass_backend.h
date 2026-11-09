#ifndef CUDA_SASS_BACKEND_H
#define CUDA_SASS_BACKEND_H

#include <vector>
#include <map>
#include <string>
#include <cstdint>

// ELF header constants
constexpr uint32_t ELF_MAGIC = 0x464C457F;  // "\x7fELF" in little-endian
constexpr uint16_t EM_CUDA = 190;           // CUDA machine type
constexpr uint32_t SHT_PROGBITS = 1;        // Program data section type
constexpr uint64_t SHF_EXECINSTR = 0x4;     // Executable section flag

// SASS instruction constants
constexpr size_t INSTR_SIZE = 16;           // 128-bit instructions
constexpr size_t CONTROL_BITS_START = 41;   // Control bits start at bit 41
constexpr size_t CONTROL_BITS_END = 57;     // Control bits end at bit 57

// ELF header structure (64-bit)
struct Elf64Header {
    uint8_t  e_ident[16];     // ELF identification
    uint16_t e_type;          // Object file type
    uint16_t e_machine;       // Machine type
    uint32_t e_version;       // Object file version
    uint64_t e_entry;         // Entry point virtual address
    uint64_t e_phoff;         // Program header table file offset
    uint64_t e_shoff;         // Section header table file offset
    uint32_t e_flags;         // Processor-specific flags
    uint16_t e_ehsize;        // ELF header size in bytes
    uint16_t e_phentsize;     // Program header table entry size
    uint16_t e_phnum;         // Program header table entry count
    uint16_t e_shentsize;     // Section header table entry size
    uint16_t e_shnum;         // Section header table entry count
    uint16_t e_shstrndx;      // Section header string table index
};

// ELF section header structure (64-bit)
struct Elf64SectionHeader {
    uint32_t sh_name;         // Section name (string table index)
    uint32_t sh_type;         // Section type
    uint64_t sh_flags;        // Section flags
    uint64_t sh_addr;         // Section virtual address at execution
    uint64_t sh_offset;       // Section file offset
    uint64_t sh_size;         // Section size in bytes
    uint32_t sh_link;         // Link to other section
    uint32_t sh_info;         // Additional section information
    uint64_t sh_addralign;    // Section alignment
    uint64_t sh_entsize;      // Entry size if section holds table
};

// SASS control codes structure
struct SASSControlCodes {
    uint8_t stall_cycles;     // 4 bits: stall cycles (0-15)
    uint8_t yield_bit;        // 1 bit: yield flag (0/1)
    uint8_t write_barrier;    // 3 bits: write barrier (0-7)
    uint8_t read_barrier;     // 3 bits: read barrier (0-7)
    uint8_t wait_mask;        // 6 bits: wait mask (0-63)
    
    // Constructor with default values
    SASSControlCodes() : stall_cycles(0), yield_bit(0), write_barrier(0), 
                        read_barrier(0), wait_mask(0) {}
    
    // Constructor from decoded values
    SASSControlCodes(uint8_t stall, uint8_t yield, uint8_t write, 
                    uint8_t read, uint8_t wait) 
        : stall_cycles(stall), yield_bit(yield), write_barrier(write), 
          read_barrier(read), wait_mask(wait) {}
};

// Instruction information structure
struct InstructionInfo {
    uint64_t offset;          // Instruction offset in file
    std::vector<uint8_t> raw_bytes;  // Raw 16-byte instruction
    SASSControlCodes control_codes;  // Decoded control codes
    
    InstructionInfo(uint64_t off, const std::vector<uint8_t>& bytes, 
                   const SASSControlCodes& codes)
        : offset(off), raw_bytes(bytes), control_codes(codes) {}
};

// Kernel information structure
struct KernelInfo {
    std::string name;         // Kernel name
    uint64_t start_offset;    // Start offset in file
    uint64_t size;           // Size in bytes
    std::vector<InstructionInfo> instructions;  // Decoded instructions
    
    // Default constructor for std::map compatibility
    KernelInfo() : name(""), start_offset(0), size(0) {}
    
    // Constructor with parameters
    KernelInfo(const std::string& n, uint64_t start, uint64_t s)
        : name(n), start_offset(start), size(s) {}
};

// Backend decoder class
class CUDASASSBackend {
private:
    std::vector<uint8_t> file_data;
    std::map<std::string, KernelInfo> kernels;
    
    // Helper function to read string from string table
    std::string readString(const std::vector<uint8_t>& str_table, uint32_t offset);
    
    // Helper function to check if bytes match ELF magic
    bool isElfHeader(const std::vector<uint8_t>& data, size_t offset);
    
    // Helper function to check if ELF is CUDA (GPU) ELF
    bool isCudaElf(const std::vector<uint8_t>& data, size_t offset);
    
    // Helper function to read little-endian values
    template<typename T>
    T readLittleEndian(const std::vector<uint8_t>& data, size_t offset);
    
    // Decode SASS control codes from instruction bytes
    SASSControlCodes decodeSASSControlCodes(const std::vector<uint8_t>& instr_bytes);
    
    // Structure to hold section info
    struct SectionInfo {
        uint64_t offset;
        std::string name;
        
        SectionInfo(uint64_t off, const std::string& n) : offset(off), name(n) {}
    };
    
    // Extract kernel name from section name
    std::string extractKernelName(const std::string& section_name);
    
    // Find executable sections in an ELF file
    std::vector<SectionInfo> findExecutableSections(const std::vector<uint8_t>& elf_data, size_t elf_offset);
    
    // Find all CUDA kernel sections in the file
    std::vector<SectionInfo> findAllCudaKernelSections();
    
    // Decode instructions in a code section
    void decodeInstructions(uint64_t section_offset, const std::string& kernel_name);

public:
    // Load binary file
    bool loadFile(const std::string& filename);
    
    // Parse ELF and decode SASS instructions
    void parseAndDecode();
    
    // Get results as map (for external use)
    const std::map<std::string, KernelInfo>& getKernels() const { return kernels; }
    
    // Check if any kernels were found
    bool hasKernels() const { return !kernels.empty(); }
    
    // Get number of kernels
    size_t getKernelCount() const { return kernels.size(); }
};

#endif // CUDA_SASS_BACKEND_H 