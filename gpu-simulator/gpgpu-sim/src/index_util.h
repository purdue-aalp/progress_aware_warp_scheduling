#ifndef INDEX_UTIL_H
#define INDEX_UTIL_H

/*
 * This file contains utility functions and structs for indexing.
 * 
 * The structs are used to index the following:
 * 1. cta_id and barrier_id
 * 2. cta_id and warpgroup_id
 * 
 * The hash functions are used to hash the structs.
 * 
 */

#include <functional>
#include <tuple>
#include <type_traits>

// Generalized hash functor for tuple types
template<typename TupleType>
struct tuple_hash {
    std::size_t operator()(const TupleType& t) const {
        return hash_tuple_impl(t, std::make_index_sequence<std::tuple_size_v<TupleType>>{});
    }
    
private:
    template<typename Tuple, std::size_t... Indices>
    std::size_t hash_tuple_impl(const Tuple& t, std::index_sequence<Indices...>) const {
        std::size_t seed = 0;
        auto hash_combine = [&seed](const auto& value) {
            seed ^= std::hash<std::decay_t<decltype(value)>>()(value) + 0x9e3779b9 + (seed << 6) + (seed >> 2);
        };
        (hash_combine(std::get<Indices>(t)), ...);
        return seed;
    }
};
struct _cta_id_and_barrier_id_pair{
    unsigned cta_id;
    unsigned barrier_id;
    
    bool operator==(const _cta_id_and_barrier_id_pair& other) const {
      return cta_id == other.cta_id && barrier_id == other.barrier_id;
    }
};
  
struct _cta_id_and_barrier_id_pair_hash {
    std::size_t operator()(const _cta_id_and_barrier_id_pair& p) const {
      return tuple_hash<std::tuple<unsigned, unsigned>>()(std::make_tuple(p.cta_id, p.barrier_id));
    }
};


struct _cta_id_and_warpgroup_id_pair{
    unsigned cta_id;
    unsigned warpgroup_id;
    bool operator==(const _cta_id_and_warpgroup_id_pair& other) const {
      return cta_id == other.cta_id && warpgroup_id == other.warpgroup_id;
    }
};

struct _cta_id_and_warpgroup_id_pair_hash{
    std::size_t operator()(const _cta_id_and_warpgroup_id_pair& k) const {
      return std::hash<unsigned>()(k.cta_id) ^ std::hash<unsigned>()(k.warpgroup_id);
    }
}; 

struct _cta_id_and_warp_id_pair{
    unsigned cta_id;
    unsigned warp_id;
    bool operator==(const _cta_id_and_warp_id_pair& other) const {
      return cta_id == other.cta_id && warp_id == other.warp_id;
    }
};

struct _cta_id_and_warp_id_pair_hash{
    std::size_t operator()(const _cta_id_and_warp_id_pair& k) const {
      return tuple_hash<std::tuple<unsigned, unsigned>>()(std::make_tuple(k.cta_id, k.warp_id));
    }
};


#endif // INDEX_UTIL_H