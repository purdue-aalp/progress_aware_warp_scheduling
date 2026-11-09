#include "trace_io.h"
#include <iostream>
#include <cstring>
#include <stdexcept>
#include <cstdlib>

// FileReader implementation
FileReader::FileReader(const std::string& filePath) : pipe(nullptr), isCompressed(false) {
    openFile(filePath);
}

FileReader::~FileReader() {
    closeFile();
}

FileReader::FileReader(FileReader&& other) noexcept
    : filePath(std::move(other.filePath)),
      plainFile(std::move(other.plainFile)),
      pipe(other.pipe),
      command(std::move(other.command)),
      isCompressed(other.isCompressed) {
    other.pipe = nullptr;
    other.isCompressed = false;
}

FileReader& FileReader::operator=(FileReader&& other) noexcept {
    if (this != &other) {
        closeFile();
        filePath = std::move(other.filePath);
        plainFile = std::move(other.plainFile);
        pipe = other.pipe;
        command = std::move(other.command);
        isCompressed = other.isCompressed;
        
        other.pipe = nullptr;
        other.isCompressed = false;
    }
    return *this;
}

bool FileReader::hasEnding(const std::string& fullString, const std::string& ending) {
    if (fullString.length() >= ending.length()) {
        return (0 == fullString.compare(fullString.length() - ending.length(),
                                        ending.length(), ending));
    }
    return false;
}

void FileReader::openFile(const std::string& filePath) {
    this->filePath = filePath;
    
    if (hasEnding(filePath, ".xz") || hasEnding(filePath, ".lzma")) {
        // Handle LZMA compressed files using xz command
        isCompressed = true;
        command = "xz -dc " + filePath;
        pipe = popen(command.c_str(), "r");
        if (!pipe) {
            throw std::runtime_error("Failed to open pipe for compressed file: " + filePath);
        }
    } else {
        // Handle plain text files
        isCompressed = false;
        plainFile = std::make_unique<std::ifstream>(filePath);
        if (!plainFile->is_open()) {
            throw std::runtime_error("Failed to open file: " + filePath);
        }
    }
}

void FileReader::closeFile() {
    if (isCompressed) {
        if (pipe) {
            pclose(pipe);
            pipe = nullptr;
        }
    } else {
        if (plainFile && plainFile->is_open()) {
            plainFile->close();
        }
    }
}

bool FileReader::readLine(std::string& line) {
    if (isCompressed) {
        // Read from pipe (compressed file)
        char* buffer = nullptr;
        size_t len = 0;
        ssize_t nread;

        // Use getline() to read from the pipe
        if ((nread = getline(&buffer, &len, pipe)) != -1) {
            line.assign(buffer, nread);  // Assign the read line to the std::string
            if (!line.empty() && line.back() == '\n') {
                line.pop_back();  // Remove the newline character
            }
            free(buffer);     // Free the buffer allocated by getline
            return true;
        }

        free(buffer);  // Free the buffer if getline failed or reached EOF
        return false;  // End of pipe or error
    } else {
        // Read from plain text file
        if (std::getline(*plainFile, line)) {
            return true;
        }
        return false;
    }
}

bool FileReader::isOpen() const {
    if (isCompressed) {
        return pipe != nullptr;
    } else {
        return plainFile && plainFile->is_open();
    }
}

// FileWriter implementation
FileWriter::FileWriter(const std::string& filePath, bool compress) 
    : pipe(nullptr), isCompressed(compress) {
    openFile(filePath, compress);
}

FileWriter::~FileWriter() {
    closeFile();
}

FileWriter::FileWriter(FileWriter&& other) noexcept
    : filePath(std::move(other.filePath)),
      plainFile(std::move(other.plainFile)),
      pipe(other.pipe),
      command(std::move(other.command)),
      isCompressed(other.isCompressed) {
    other.pipe = nullptr;
    other.isCompressed = false;
}

FileWriter& FileWriter::operator=(FileWriter&& other) noexcept {
    if (this != &other) {
        closeFile();
        filePath = std::move(other.filePath);
        plainFile = std::move(other.plainFile);
        pipe = other.pipe;
        command = std::move(other.command);
        isCompressed = other.isCompressed;
        
        other.pipe = nullptr;
        other.isCompressed = false;
    }
    return *this;
}

bool FileWriter::hasEnding(const std::string& fullString, const std::string& ending) {
    if (fullString.length() >= ending.length()) {
        return (0 == fullString.compare(fullString.length() - ending.length(),
                                        ending.length(), ending));
    }
    return false;
}

void FileWriter::openFile(const std::string& filePath, bool compress) {
    this->filePath = filePath;
    
    if (compress || hasEnding(filePath, ".xz") || hasEnding(filePath, ".lzma")) {
        // Handle LZMA compressed files using xz command
        isCompressed = true;
        command = "xz -c > " + filePath;
        pipe = popen(command.c_str(), "w");
        if (!pipe) {
            throw std::runtime_error("Failed to create pipe for compressed file: " + filePath);
        }
    } else {
        // Handle plain text files
        isCompressed = false;
        plainFile = std::make_unique<std::ofstream>(filePath);
        if (!plainFile->is_open()) {
            throw std::runtime_error("Failed to create file: " + filePath);
        }
    }
}

void FileWriter::closeFile() {
    if (isCompressed) {
        if (pipe) {
            pclose(pipe);
            pipe = nullptr;
        }
    } else {
        if (plainFile && plainFile->is_open()) {
            plainFile->close();
        }
    }
}

bool FileWriter::writeLine(const std::string& line) {
    return writeData(line.c_str(), line.length()) && writeData("\n", 1);
}

bool FileWriter::writeData(const char* data, size_t size) {
    if (isCompressed) {
        // Write to pipe (compressed file)
        size_t written = fwrite(data, 1, size, pipe);
        return written == size;
    } else {
        // Write to plain text file
        plainFile->write(data, size);
        return plainFile->good();
    }
}

bool FileWriter::isOpen() const {
    if (isCompressed) {
        return pipe != nullptr;
    } else {
        return plainFile && plainFile->is_open();
    }
} 