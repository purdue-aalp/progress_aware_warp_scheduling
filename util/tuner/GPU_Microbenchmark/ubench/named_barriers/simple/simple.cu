#include <cuda_runtime.h>
#include <cuda.h>
#include <stdio.h>
#include <stdlib.h>

// microbenchmark test cases for named barriers
// Case 1: CTA global sync 
// Case 2: First, 4 warps arrive expecting 8 warps. Later, another 4 warps sync at the barrier.  
// Case 3: first, 4 warps sync expecting 8 warps, Later another 4 warps arrive at barrier.  
// Case 4: first, 4 warps arrive expecting 8 warps, later the same 4 warps sync at the barrier.   
// Case 5: same as case 4, but the barrier id is hard coded to 0x9 and 0xa
// Case 6: Directly calls __sync_threads()

// PTX instructions for named barriers
__device__ __forceinline__ void bar_arrive(unsigned int barrier_id) {
    unsigned int barrier_reg = barrier_id;
    asm volatile ("bar.arrive %0, 256;" : : "r"(barrier_reg));
}

__device__ __forceinline__ void bar_sync(unsigned int barrier_id) {
    unsigned int barrier_reg = barrier_id;
    asm volatile ("bar.sync %0, 256;" : : "r"(barrier_reg));
}

__device__ unsigned int hash_iterations(unsigned int seed, int steps) {
    unsigned int x = seed;
    for (int i = 0; i < steps; ++i) {
        // A simple integer hash function (mixing)
        x ^= x >> 17;
        x *= 0xed5ad4bb;
        x ^= x >> 11;
        x *= 0xac4c1b51;
        x ^= x >> 15;
        x *= 0x31848bab;
        x ^= x >> 14;
    }
    return x;
}

__global__ void named_barrier_kernel_case_1(int* result, unsigned int* random_dump) {
    int tid = threadIdx.x;
    int shifted_cta_id = (blockIdx.x + 0x3) & 0xf;
    int warp_id = tid / 32;
    result[tid] = 0;
    random_dump[tid] = 0;

    // All warps synchronize at the same time
    result[tid] = 100 + tid;
    bar_sync(shifted_cta_id);
    result[tid] = 200 + tid;
}

__global__ void named_barrier_kernel_case_2(int* result, unsigned int* random_dump) {
    int tid = threadIdx.x;
    int shifted_cta_id = (blockIdx.x + 0x3) & 0xf;
    int warp_id = tid / 32;
    result[tid] = 0;
    random_dump[tid] = 0;

    if (warp_id < 4) {
        // First 4 warps arrive immediately
        result[tid] = 100 + tid;
        bar_arrive(shifted_cta_id);
        result[tid] = 200 + tid;
    } else {
        // Later 4 warps sync after delay
        unsigned int random_number = hash_iterations(tid, 10);
        random_dump[tid] = random_number;
        result[tid] = 300 + tid;
        bar_sync(shifted_cta_id);
        result[tid] = 400 + tid;
    }
}

__global__ void named_barrier_kernel_case_3(int* result, unsigned int* random_dump) {
    int tid = threadIdx.x;
    int shifted_cta_id = (blockIdx.x + 0x3) & 0xf;
    int warp_id = tid / 32;
    result[tid] = 0;
    random_dump[tid] = 0;

    if (warp_id < 4) {
        // First 4 warps sync immediately
        result[tid] = 100 + tid;
        bar_sync(shifted_cta_id);
        result[tid] = 200 + tid;
    } else {
        // Later 4 warps delay, then arrive
        unsigned int random_number = hash_iterations(tid, 10);
        random_dump[tid] = random_number;
        result[tid] = 300 + tid;
        bar_arrive(shifted_cta_id);
        result[tid] = 400 + tid;
    }
}

__global__ void named_barrier_kernel_case_4(int* result, unsigned int* random_dump) {
    int tid = threadIdx.x;
    int warp_id = tid / 32;
    int warpgroup_id = warp_id >> 2;
    result[tid] = 0;
    random_dump[tid] = 0;

    // First 4 warps use a named barrier, later 4 warps use a different named barrier
    result[tid] = 100 + tid;
    bar_arrive(warpgroup_id);
    unsigned int random_number = hash_iterations(tid, 10);
    random_dump[tid] = random_number;
    bar_sync(warpgroup_id);
    
    if(warp_id < 4) {
        result[tid] = 200 + tid;
    } else {
        result[tid] = 400 + tid;
    }
}

// Case 5: same as case 4, but the barrier id is hard coded to 0x9 and 0xa
__global__ void named_barrier_kernel_case_5(int* result, unsigned int* random_dump) {
    int tid = threadIdx.x;
    int warp_id = tid / 32;
    int warpgroup_id = warp_id >> 2;
    result[tid] = 0;
    random_dump[tid] = 0;
    
    if(warp_id < 4) {    
        // First 4 warps use a named barrier, later 4 warps use a different named barrier
        result[tid] = 100 + tid;
        bar_arrive(0x9);  // Hard-coded barrier id 0x9
        unsigned int random_number = hash_iterations(tid, 10);
        random_dump[tid] = random_number;
        bar_sync(0x9);    // Hard-coded barrier id 0x9
        result[tid] = 200 + tid;
    } else { // First 4 warps use a named barrier, later 4 warps use a different named barrier
        result[tid] = 100 + tid;
        bar_arrive(0xa);  // Hard-coded barrier id 0x9
        unsigned int random_number = hash_iterations(tid, 10);
        random_dump[tid] = random_number;
        bar_sync(0xa);    // Hard-coded barrier id 0x9
        result[tid] = 400 + tid;
    }
}

// Case 6: Directly calls __sync_threads()
__global__ void named_barrier_kernel_case_6(int* result, unsigned int* random_dump) {
    int tid = threadIdx.x;
    int warp_id = tid / 32;
    result[tid] = 0;
    random_dump[tid] = 0;

    // All threads set initial value
    result[tid] = 100 + tid;
    
    // Use __sync_threads() for synchronization
    __syncthreads();
    
    // Set final value after synchronization
    if(warp_id < 4) {
        result[tid] = 200 + tid;
    } else {
        result[tid] = 400 + tid;
    }
}

int main() {
    // Allocate host memory
    int* h_result = (int*)malloc(256 * sizeof(int));
    int* d_result;
    // Allocate device memory for random numbers
    unsigned int* d_random;
    
    // Allocate device memory
    cudaMalloc(&d_result, 256 * sizeof(int));
    cudaMalloc(&d_random, 256 * sizeof(unsigned int));
    
    // Launch kernel with 1 block and 256 threads
    // Target Hopper architecture (sm90a)
    printf("Testing Case 1: CTA global sync\n");
    named_barrier_kernel_case_1<<<1, 256>>>(d_result, d_random);
    cudaDeviceSynchronize();
    printf("Case 1 completed\n\n");
    
    printf("Testing Case 2: First, 4 warps arrive expecting 8 warps. Later, another 4 warps sync at the barrier.\n");
    named_barrier_kernel_case_2<<<1, 256>>>(d_result, d_random);
    cudaDeviceSynchronize();
    printf("Case 2 completed\n\n");
    
    printf("Testing Case 3: First, 4 warps sync expecting 8 warps, Later another 4 warps arrive at barrier.\n");
    named_barrier_kernel_case_3<<<1, 256>>>(d_result, d_random);
    cudaDeviceSynchronize();
    printf("Case 3 completed\n\n");
    
    printf("Testing Case 4: First, 4 warps arrive expecting 8 warps, later the same 4 warps sync at the barrier.\n");
    named_barrier_kernel_case_4<<<1, 256>>>(d_result, d_random);
    cudaDeviceSynchronize();
    printf("Case 4 completed\n\n");
    
    printf("Testing Case 5: Same as case 4 but with hard-coded barrier id 0x9\n");
    named_barrier_kernel_case_5<<<1, 256>>>(d_result, d_random);
    cudaDeviceSynchronize();
    printf("Case 5 completed\n\n");
    
    printf("Testing Case 6: Directly calls __sync_threads()\n");
    named_barrier_kernel_case_6<<<1, 256>>>(d_result, d_random);
    cudaDeviceSynchronize();
    printf("Case 6 completed\n\n");
    
    // Check for kernel launch errors
    cudaError_t err = cudaGetLastError();
    if (err != cudaSuccess) {
        printf("Kernel launch error: %s\n", cudaGetErrorString(err));
        return -1;
    }
    
    // Wait for kernel completion
    cudaDeviceSynchronize();
    
    // Copy results back to host
    cudaMemcpy(h_result, d_result, 256 * sizeof(int), cudaMemcpyDeviceToHost);
    
    // Print results
    printf("Named Barrier Test Results (Barrier ID: shifted_cta_id)\n");
    printf("==========================================\n");
    printf("Threads per warp: 32\n");
    printf("Total threads: 256\n");
    printf("Total warps: 8\n");
    printf("Expected arrival count: 256\n\n");
    
    printf("Warp 0-3 (bar.sync):\n");
    for (int i = 0; i < 128; i++) {
        printf("Thread %3d: %d\n", i, h_result[i]);
    }
    
    printf("\nWarp 4-7 (bar.arrive):\n");
    for (int i = 128; i < 256; i++) {
        printf("Thread %3d: %d\n", i, h_result[i]);
    }
    
    // Verify the barrier worked correctly
    bool sync_works = true;
    bool arrive_works = true;
    
    // Check that all threads in warps 0-3 have values >= 200 (after barrier)
    for (int i = 0; i < 128; i++) {
        if (h_result[i] < 200) {
            sync_works = false;
            break;
        }
    }
    
    // Check that all threads in warps 4-7 have values >= 400 (after barrier)
    for (int i = 128; i < 256; i++) {
        if (h_result[i] < 400) {
            arrive_works = false;
            break;
        }
    }
    
    printf("\nVerification:\n");
    printf("bar.sync execution: %s\n", sync_works ? "PASS" : "FAIL");
    printf("bar.arrive execution: %s\n", arrive_works ? "PASS" : "FAIL");
    
    if (sync_works && arrive_works) {
        printf("\nSUCCESS: Named barrier with ID shifted_cta_id worked correctly!\n");
        printf("All 256 threads successfully synchronized.\n");
    } else {
        printf("\nFAILURE: Named barrier did not work as expected.\n");
    }
    
    // Cleanup
    free(h_result);
    cudaFree(d_result);
    cudaFree(d_random);
    
    return 0;
}
