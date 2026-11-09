#include "barrier_config.h"

std::map<int, std::set<std::string>> createBarrierPoints_null(){
    return {};
}
std::map<int, std::pair<int, int>> createWarpBarrierConfig_null(){
    return {};
}

// Hardcoded barrier points for each warp
std::map<int, std::set<std::string>> createBarrierPoints_fp16_b1_h64_q1024_k1024_d128_prioritize_sfu() {
    std::map<int, std::set<std::string>> barrierPoints;
    
    // Example barrier points for each warp (0-15)
    // These are example PC values - replace with actual barrier points for your use case
    // Using proper hexadecimal values that start with 0-9, a-f, A-F

    // Below: bar.sync points of traces_fp16_b1_h64_q1024_k1024_d128
    // barrierPoints[0] = {"c700", "e430", "e680"}; // 10 per warp. Last occurence is irrelevant.
    // barrierPoints[1] = {"c700", "e430", "e680"};
    // barrierPoints[2] = {"c700", "e430", "e680"};
    // barrierPoints[3] = {"c700", "e430", "e680"};
    // barrierPoints[4] = {"c700", "e430", "e680"}; // 10 per warp
    // barrierPoints[5] = {"c700", "e430", "e680"};
    // barrierPoints[6] = {"c700", "e430", "e680"};
    // barrierPoints[7] = {"c700", "e430", "e680"}; 
    barrierPoints[0] = {"cf80", "ddc0"}; // markers for start and end of SFU intensive regions. 16 per warp
    barrierPoints[1] = {"cf80", "ddc0"};
    barrierPoints[2] = {"cf80", "ddc0"};
    barrierPoints[3] = {"cf80", "ddc0"};
    barrierPoints[4] = {"cf80", "ddc0"}; // 16 per warp
    barrierPoints[5] = {"cf80", "ddc0"};
    barrierPoints[6] = {"cf80", "ddc0"};
    barrierPoints[7] = {"cf80", "ddc0"}; 
    barrierPoints[8] = {"6800", "68a0", "69a0", "7030", "76c0", "89b0"}; // 18 per warp. First two occurences are irrelevant.
    barrierPoints[9] = {"6800", "68a0", "69a0", "7030", "76c0", "89b0"};
    barrierPoints[10] = {"6800", "68a0", "69a0", "7030", "76c0", "89b0"};
    barrierPoints[11] = {"6800", "68a0", "69a0", "7030", "76c0", "89b0"};
    barrierPoints[12] = {"9f50", "a430", "a910", "b520", "bc50", "c080"}; // 18 per warp
    barrierPoints[13] = {};
    barrierPoints[14] = {};
    barrierPoints[15] = {};
    
    // Below: bar.arrive points of traces_fp16_b1_h64_q1024_k1024_d128
    // barrierPoints[0] = {"cee0", "e670"}; // 9 per warp
    // barrierPoints[1] = {"cee0", "e670"};
    // barrierPoints[2] = {"cee0", "e670"};
    // barrierPoints[3] = {"cee0", "e670"};
    // barrierPoints[4] = {"cee0", "e670"}; // 9 per warp
    // barrierPoints[5] = {"cee0", "e670"};
    // barrierPoints[6] = {"cee0", "e670"};
    // barrierPoints[7] = {"cee0", "e670"}; 
    // barrierPoints[8] = {"6840", "6ff0", "7640", "76b0", "7730", "89f0"}; // 18 per warp. 
    // barrierPoints[9] = {"6840", "6ff0", "7640", "76b0", "7730", "89f0"};
    // barrierPoints[10] = {"6840", "6ff0", "7640", "76b0", "7730", "89f0"};
    // barrierPoints[11] = {"6840", "6ff0", "7640", "76b0", "7730", "89f0"};
    // barrierPoints[12] = {"a400", "a890", "b4d0", "bb10", "c550", "c5a0"}; // 18 per warp
    // barrierPoints[13] = {};
    // barrierPoints[14] = {};
    // barrierPoints[15] = {};

    // Below: bar.sync points of traces_fp16_b1_h64_q1024_k1024_d64
    // barrierPoints[0] = {"9720", "b070", "b690"}; // 10 per warp. Last occurence is irrelevant.
    // barrierPoints[1] = {"9720", "b070", "b690"};
    // barrierPoints[2] = {"9720", "b070", "b690"};
    // barrierPoints[3] = {"9720", "b070", "b690"};
    // barrierPoints[4] = {"9720", "b070", "b690"}; // 10 per warp
    // barrierPoints[5] = {"9720", "b070", "b690"};
    // barrierPoints[6] = {"9720", "b070", "b690"};
    // barrierPoints[7] = {"9720", "b070", "b690"}; 
    // barrierPoints[8] = {"5140", "51e0", "52e0", "56f0", "5b00", "66d0"}; // 18 per warp, first two occurences are irrelevant.
    // barrierPoints[9] = {"5140", "51e0", "52e0", "56f0", "5b00", "66d0"};
    // barrierPoints[10] = {"5140", "51e0", "52e0", "56f0", "5b00", "66d0"};
    // barrierPoints[11] = {"5140", "51e0", "52e0", "56f0", "5b00", "66d0"};
    // barrierPoints[12] = {"7590", "7860", "7ad0", "8690", "8ca0", "9090"}; // 18 per warp
    // barrierPoints[13] = {};
    // barrierPoints[14] = {};
    // barrierPoints[15] = {};
    
    return barrierPoints;
}

// Custom initial values and steps for each warp's barrier counter
std::map<int, std::pair<int, int>> createWarpBarrierConfig_fp16_b1_h64_q1024_k1024_d128_prioritize_sfu() {
    std::map<int, std::pair<int, int>> config;
    
    // Format: {warp_id, {initial_value, step}}
    // Example: warp 0 starts at 10 and increments by 2

    // Below: bar.sync points of traces_fp16_b1_h64_q1024_k1024_d128
    // config[0] = {-1, 2};
    // config[1] = {-1, 2};
    // config[2] = {-1, 2};
    // config[3] = {-1, 2};
    // config[4] = {0, 2};
    // config[5] = {0, 2};
    // config[6] = {0, 2};
    // config[7] = {0, 2};
    config[0] = {0, 1};
    config[1] = {0, 1};
    config[2] = {0, 1};
    config[3] = {0, 1};
    config[4] = {1, 1};
    config[5] = {1, 1};
    config[6] = {1, 1};
    config[7] = {1, 1};
    // config[8] = {0, 1};
    // config[9] = {0, 1};
    // config[10] = {0, 1};
    // config[11] = {0, 1};
    config[8] = {0, 1};
    config[9] = {0, 1};
    config[10] = {0, 1};
    config[11] = {0, 1};
    config[12] = {-1, 1};
    config[13] = {0, 1};
    config[14] = {0, 1};
    config[15] = {0, 1};
    
    // Below: bar.arrive points of traces_fp16_b1_h64_q1024_k1024_d128
    // config[0] = {1, 2};
    // config[1] = {1, 2};
    // config[2] = {1, 2};
    // config[3] = {1, 2};
    // config[4] = {2, 2};
    // config[5] = {2, 2};
    // config[6] = {2, 2};
    // config[7] = {2, 2};
    // config[8] = {3, 1};
    // config[9] = {3, 1};
    // config[10] = {3, 1};
    // config[11] = {3, 1};
    // config[12] = {0, 1};
    // config[13] = {0, 1};
    // config[14] = {0, 1};
    // config[15] = {0, 1};

    // Below: bar.sync points of traces_fp16_b1_h64_q1024_k1024_d64
    // config[0] = {-1, 2};
    // config[1] = {-1, 2};
    // config[2] = {-1, 2};
    // config[3] = {-1, 2};
    // config[4] = {0, 2};
    // config[5] = {0, 2};
    // config[6] = {0, 2};
    // config[7] = {0, 2};
    // config[8] = {0, 1};
    // config[9] = {0, 1};
    // config[10] = {0, 1};
    // config[11] = {0, 1};
    // config[12] = {-1, 1};
    // config[13] = {0, 1};
    // config[14] = {0, 1};
    // config[15] = {0, 1};

    return config;
}


// Hardcoded barrier points for each warp
std::map<int, std::set<std::string>> createBarrierPoints_fp16_b1_h64_q1024_k1024_d64_prioritize_sfu() {
    std::map<int, std::set<std::string>> barrierPoints;
   
    barrierPoints[0] = {"9f80", "add0"}; // markers for start and end of SFU intensive regions. 16 per warp
    barrierPoints[1] = {"9f80", "add0"};
    barrierPoints[2] = {"9f80", "add0"};
    barrierPoints[3] = {"9f80", "add0"};
    barrierPoints[4] = {"9f80", "add0"}; // 16 per warp
    barrierPoints[5] = {"9f80", "add0"};
    barrierPoints[6] = {"9f80", "add0"};
    barrierPoints[7] = {"9f80", "add0"}; 
    barrierPoints[8] = {"5140", "51e0", "52e0", "56f0", "5b00", "66d0"}; // 18 per warp. First two occurences are irrelevant.
    barrierPoints[9] = {"5140", "51e0", "52e0", "56f0", "5b00", "66d0"};
    barrierPoints[10] = {"5140", "51e0", "52e0", "56f0", "5b00", "66d0"};
    barrierPoints[11] = {"5140", "51e0", "52e0", "56f0", "5b00", "66d0"};
    barrierPoints[12] = {"7590", "7860", "7ad0", "8690", "8ca0", "9090"}; // 18 per warp
    barrierPoints[13] = {};
    barrierPoints[14] = {};
    barrierPoints[15] = {};
    
    
    return barrierPoints;
}

// Custom initial values and steps for each warp's barrier counter
std::map<int, std::pair<int, int>> createWarpBarrierConfig_fp16_b1_h64_q1024_k1024_d64_prioritize_sfu() {
    std::map<int, std::pair<int, int>> config;
    
    config[0] = {0, 1};
    config[1] = {0, 1};
    config[2] = {0, 1};
    config[3] = {0, 1};
    config[4] = {1, 1};
    config[5] = {1, 1};
    config[6] = {1, 1};
    config[7] = {1, 1};
    config[8] = {0, 1};
    config[9] = {0, 1};
    config[10] = {0, 1};
    config[11] = {0, 1};
    config[12] = {-1, 1};
    config[13] = {0, 1};
    config[14] = {0, 1};
    config[15] = {0, 1};
    
    return config;
}
