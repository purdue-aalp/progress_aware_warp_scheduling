#ifndef BARRIER_CONFIG_H
#define BARRIER_CONFIG_H

#include <map>
#include <set>
#include <string>
#include <utility>

std::map<int, std::set<std::string>> createBarrierPoints_null();
std::map<int, std::pair<int, int>> createWarpBarrierConfig_null();


// Function declarations for creating barrier configurations
std::map<int, std::set<std::string>> createBarrierPoints_fp16_b1_h64_q1024_k1024_d128_prioritize_sfu();
std::map<int, std::pair<int, int>> createWarpBarrierConfig_fp16_b1_h64_q1024_k1024_d128_prioritize_sfu();

std::map<int, std::set<std::string>> createBarrierPoints_fp16_b1_h64_q1024_k1024_d64_prioritize_sfu();
std::map<int, std::pair<int, int>> createWarpBarrierConfig_fp16_b1_h64_q1024_k1024_d64_prioritize_sfu();
#endif // BARRIER_CONFIG_H
