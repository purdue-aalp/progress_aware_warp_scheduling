#ifndef TRACE_IO_H
#define TRACE_IO_H

#include <string>
#include <fstream>
#include <memory>
#include <cstdio>

class FileReader {
public:
    FileReader(const std::string& filePath);
    
    // Destructor to close the file
    ~FileReader();
    
    // It does not make sense to implement copy semantics for FileReader
    FileReader(const FileReader&) = delete;
    FileReader& operator=(const FileReader&) = delete;
    
    // Move semantics can be supported
    FileReader(FileReader&&) noexcept;
    FileReader& operator=(FileReader&&) noexcept;
    
    // Read one line
    bool readLine(std::string& line);
    
    // Check if file is open and readable
    bool isOpen() const;
    
    // Get the file path
    const std::string& getFilePath() const { return filePath; }
    
    // Check if the input file is compressed
    bool isInputCompressed() const { return isCompressed; }

private:
    std::string filePath;
    std::unique_ptr<std::ifstream> plainFile;
    FILE* pipe;
    std::string command;
    bool isCompressed;
    
    // Helper function to check if a string ends with a specific suffix
    bool hasEnding(const std::string& fullString, const std::string& ending);
    
    void openFile(const std::string& filePath);
    void closeFile();
};

class FileWriter {
public:
    FileWriter(const std::string& filePath, bool compress = false);
    
    // Destructor to close the file
    ~FileWriter();
    
    // It does not make sense to implement copy semantics for FileWriter
    FileWriter(const FileWriter&) = delete;
    FileWriter& operator=(const FileWriter&) = delete;
    
    // Move semantics can be supported
    FileWriter(FileWriter&&) noexcept;
    FileWriter& operator=(FileWriter&&) noexcept;
    
    // Write a line
    bool writeLine(const std::string& line);
    
    // Write raw data
    bool writeData(const char* data, size_t size);
    
    // Check if file is open and writable
    bool isOpen() const;
    
    // Get the file path
    const std::string& getFilePath() const { return filePath; }

private:
    std::string filePath;
    std::unique_ptr<std::ofstream> plainFile;
    FILE* pipe;
    std::string command;
    bool isCompressed;
    
    // Helper function to check if a string ends with a specific suffix
    bool hasEnding(const std::string& fullString, const std::string& ending);
    
    void openFile(const std::string& filePath, bool compress);
    void closeFile();
};

#endif // TRACE_IO_H 