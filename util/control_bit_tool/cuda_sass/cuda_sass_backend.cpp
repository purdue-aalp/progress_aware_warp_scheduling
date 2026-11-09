#include "cuda_sass_backend.h"
#include <iostream>
#include <fstream>
#include <algorithm>
#include <stdexcept>

// Helper function to read string from string table
std::string CUDASASSBackend::readString(const std::vector<uint8_t>& str_table, uint32_t offset) {
    std::string result;
    for (size_t i = offset; i < str_table.size() && str_table[i] != 0; ++i) {
        result += static_cast<char>(str_table[i]);
    }
    return result;
}

// Helper function to check if bytes match ELF magic
bool CUDASASSBackend::isElfHeader(const std::vector<uint8_t>& data, size_t offset) {
    if (offset + 4 > data.size()) return false;
    return data[offset] == 0x7f && data[offset + 1] == 0x45 && 
           data[offset + 2] == 0x4c && data[offset + 3] == 0x46;
}

// Helper function to check if ELF is CUDA (GPU) ELF
bool CUDASASSBackend::isCudaElf(const std::vector<uint8_t>& data, size_t offset) {
    if (offset + 20 > data.size()) return false;
    
    // Check e_machine field at offset 18 (little-endian)
    uint16_t e_machine = static_cast<uint16_t>(data[offset + 18]) | 
                        (static_cast<uint16_t>(data[offset + 19]) << 8);
    return e_machine == EM_CUDA;
}

// Helper function to read little-endian values
template<typename T>
T CUDASASSBackend::readLittleEndian(const std::vector<uint8_t>& data, size_t offset) {
    T result = 0;
    for (size_t i = 0; i < sizeof(T); ++i) {
        result |= static_cast<T>(data[offset + i]) << (8 * i);
    }
    return result;
}

// Decode SASS control codes from instruction bytes
SASSControlCodes CUDASASSBackend::decodeSASSControlCodes(const std::vector<uint8_t>& instr_bytes) {
    if (instr_bytes.size() < 16) {
        return SASSControlCodes(); // Return default if insufficient bytes
    }
    
    // Build 64-bit integer from bytes 8-15 (little-endian)
    uint64_t enc = 0;
    for (int i = 0; i < 8; ++i) {
        enc |= static_cast<uint64_t>(instr_bytes[8 + i]) << (8 * i);
    }
    
    // Extract control fields using bit manipulation
    uint8_t stall = static_cast<uint8_t>((enc >> 41) & 0xF);
    uint8_t yield = static_cast<uint8_t>((enc >> 45) & 0x1);
    uint8_t write_barrier = static_cast<uint8_t>((enc >> 46) & 0x7);
    uint8_t read_barrier = static_cast<uint8_t>((enc >> 49) & 0x7);
    uint8_t wait_mask = static_cast<uint8_t>((enc >> 52) & 0x3F);
    
    return SASSControlCodes(stall, yield, write_barrier, read_barrier, wait_mask);
}

// Extract kernel name from section name
std::string CUDASASSBackend::extractKernelName(const std::string& section_name) {
    if (section_name.find(".text.") == 0) {
        // Extract everything after ".text."
        return section_name.substr(6); // ".text." is 6 characters
    } else if (section_name.find(".text") == 0) {
        // Just ".text" without additional name
        return "unnamed_kernel";
    } else {
        // Not a .text section, use section name as is
        return section_name;
    }
}

// Find executable sections in an ELF file
std::vector<CUDASASSBackend::SectionInfo> CUDASASSBackend::findExecutableSections(const std::vector<uint8_t>& elf_data, size_t elf_offset) {
    std::vector<SectionInfo> code_sections;
    
    if (elf_data.size() < elf_offset + sizeof(Elf64Header)) {
        return code_sections;
    }
    
    // Read section header info from ELF header
    uint64_t e_shoff = readLittleEndian<uint64_t>(elf_data, elf_offset + 0x28);
    uint16_t e_shentsize = readLittleEndian<uint16_t>(elf_data, elf_offset + 0x3A);
    uint16_t e_shnum = readLittleEndian<uint16_t>(elf_data, elf_offset + 0x3C);
    uint16_t e_shstrndx = readLittleEndian<uint16_t>(elf_data, elf_offset + 0x3E);
    
    if (e_shoff == 0 || e_shentsize == 0 || e_shnum == 0) {
        return code_sections;
    }
    
    // Load section name string table
    size_t shstr_hdr_offset = elf_offset + e_shoff + e_shstrndx * e_shentsize;
    if (shstr_hdr_offset + sizeof(Elf64SectionHeader) > elf_data.size()) {
        return code_sections;
    }
    
    uint64_t shstr_offset = readLittleEndian<uint64_t>(elf_data, shstr_hdr_offset + 0x18);
    uint64_t shstr_size = readLittleEndian<uint64_t>(elf_data, shstr_hdr_offset + 0x20);
    
    if (elf_offset + shstr_offset + shstr_size > elf_data.size()) {
        return code_sections;
    }
    
    std::vector<uint8_t> str_table(elf_data.begin() + elf_offset + shstr_offset,
                                  elf_data.begin() + elf_offset + shstr_offset + shstr_size);
    
    // Iterate all section headers
    for (uint16_t i = 0; i < e_shnum; ++i) {
        size_t section_hdr_offset = elf_offset + e_shoff + i * e_shentsize;
        if (section_hdr_offset + sizeof(Elf64SectionHeader) > elf_data.size()) {
            continue;
        }
        
        uint32_t sh_name = readLittleEndian<uint32_t>(elf_data, section_hdr_offset + 0x00);
        uint32_t sh_type = readLittleEndian<uint32_t>(elf_data, section_hdr_offset + 0x04);
        uint64_t sh_flags = readLittleEndian<uint64_t>(elf_data, section_hdr_offset + 0x08);
        uint64_t sh_offset = readLittleEndian<uint64_t>(elf_data, section_hdr_offset + 0x18);
        
        std::string name = readString(str_table, sh_name);
        bool is_text_name = (name.find(".text") == 0);
        bool is_exec = (sh_flags & SHF_EXECINSTR) != 0;
        
        // SHT_PROGBITS == 1 (program data)
        if (sh_type == SHT_PROGBITS && (is_text_name || is_exec)) {
            std::string kernel_name = extractKernelName(name);
            code_sections.emplace_back(elf_offset + sh_offset, kernel_name);
        }
    }
    
    return code_sections;
}

// Find all CUDA kernel sections in the file
std::vector<CUDASASSBackend::SectionInfo> CUDASASSBackend::findAllCudaKernelSections() {
    std::vector<SectionInfo> results;
    
    // Scan entire file for ELF headers
    for (size_t i = 0; i < file_data.size() - 4; ++i) {
        if (isElfHeader(file_data, i)) {
            if (isCudaElf(file_data, i)) {
                // This is a GPU ELF, find its executable sections
                std::vector<SectionInfo> inner_sections = findExecutableSections(file_data, i);
                for (const SectionInfo& section : inner_sections) {
                    results.push_back(section);
                }
            }
        }
    }
    
    return results;
}

// Decode instructions in a code section
void CUDASASSBackend::decodeInstructions(uint64_t section_offset, const std::string& kernel_name) {
    if (section_offset >= file_data.size()) return;
    
    // Calculate section size (assume it goes to the next section or end of file)
    uint64_t section_size = file_data.size() - section_offset;
    
    // Create kernel info
    KernelInfo kernel(kernel_name, section_offset, section_size);
    
    // Decode instructions (16 bytes each)
    for (uint64_t offset = section_offset; 
         offset + INSTR_SIZE <= file_data.size(); 
         offset += INSTR_SIZE) {
        
        // Extract 16-byte instruction
        std::vector<uint8_t> instr_bytes(file_data.begin() + offset,
                                       file_data.begin() + offset + INSTR_SIZE);
        
        // Decode control codes
        SASSControlCodes control_codes = decodeSASSControlCodes(instr_bytes);
        
        // Create instruction info
        InstructionInfo instr_info(offset, instr_bytes, control_codes);
        kernel.instructions.push_back(instr_info);
    }
    
    // Store kernel info
    kernels[kernel_name] = kernel;
}

// Load binary file
bool CUDASASSBackend::loadFile(const std::string& filename) {
    std::ifstream file(filename, std::ios::binary);
    if (!file.is_open()) {
        std::cerr << "Error: Could not open file " << filename << std::endl;
        return false;
    }
    
    // Read entire file into memory
    file.seekg(0, std::ios::end);
    size_t file_size = file.tellg();
    file.seekg(0, std::ios::beg);
    
    file_data.resize(file_size);
    file.read(reinterpret_cast<char*>(file_data.data()), file_size);
    
    std::cout << "Loaded file: " << filename << " (" << file_size << " bytes)" << std::endl;
    return true;
}

// Parse ELF and decode SASS instructions
void CUDASASSBackend::parseAndDecode() {
    std::vector<SectionInfo> kernel_sections = findAllCudaKernelSections();
    
    std::cout << "Found " << kernel_sections.size() << " CUDA kernel sections" << std::endl;
    
    for (size_t i = 0; i < kernel_sections.size(); ++i) {
        const SectionInfo& section = kernel_sections[i];
        std::string kernel_name = section.name;
        
        // Handle duplicate kernel names by adding a suffix if needed
        std::string unique_name = kernel_name;
        int suffix = 1;
        while (kernels.find(unique_name) != kernels.end()) {
            unique_name = kernel_name + "_" + std::to_string(suffix);
            suffix++;
        }
        
        // std::cout << "Decoding " << unique_name << " at offset 0x" 
        //          << std::hex << section.offset << std::dec << std::endl;
        
        decodeInstructions(section.offset, unique_name);
    }
} 