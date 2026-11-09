#include "shader.h"

#include <algorithm>

#include "gpu-sim.h"

// only visible in this file
constexpr static bool debug = false;

void 
tensor_core::throughput_emulator::enqueue_pre_commit_job_from_instruction
(int queue_id, const warp_inst_t *inst){
    assert(inst->op == TENSOR_CORE_OP);
    assert(!inst->m_is_gmma_wait);

    assert(queue_id == inst->warp_id() % 4);

    int element_size_bits = inst->m_gmma_element_bits;
    int total_muls = inst->m_gmma_M_dim * inst->m_gmma_N_dim * inst->m_gmma_K_dim;

    // job is pushed to the back of the queue
    wgmma_job job(element_size_bits, total_muls, wgmma_job::type::INSTRUCTION);
    unmerged_jobs[queue_id].push_back(job);

    // Safety hatch
    assert(unmerged_jobs[queue_id].size() <= 2048);
}

void
tensor_core::throughput_emulator::commit_jobs(int queue_id){
    // Uncommitted jobs are at the back of the queue.
    // Front of the queue are committed but unmerged jobs.
    auto it = unmerged_jobs[queue_id].begin();
    while(it != unmerged_jobs[queue_id].end()
        && it->job_type != wgmma_job::type::INSTRUCTION){
        ++it;
    }

    const auto first_unmerged_job_it = it;
    tensor_core::wgmma_job new_job(0, 0, wgmma_job::type::WARP_COMMIT);
    for(it = first_unmerged_job_it; it != unmerged_jobs[queue_id].end(); ++it){
        assert(new_job.element_size_bits == 0 || new_job.element_size_bits == it->element_size_bits);
        new_job.element_size_bits = it->element_size_bits;
        new_job.total_muls += it->total_muls;
    }

    // What happens if the queue contained no unmerged jobs? A WARP_COMMIT job
    // is created with 0 muls. This is necessary to support the PTX
    // specification that an empty group can be created from a lone commit
    // instruction. 
    unmerged_jobs[queue_id].erase(first_unmerged_job_it, unmerged_jobs[queue_id].end());
    unmerged_jobs[queue_id].push_back(new_job);
    committed_unmerged_jobs_count[queue_id] += 1;

    // Safety hatch
    assert(committed_unmerged_jobs_count[queue_id] <= 2048);

    try_merge_committed_jobs();
}

bool
tensor_core::throughput_emulator::try_merge_committed_jobs(){
    bool all_queues_have_committed_groups = 
        std::all_of(
                std::begin(committed_unmerged_jobs_count), 
                std::end(committed_unmerged_jobs_count), 
                [](int count){ return count>0; });
    
    if(!all_queues_have_committed_groups){
        return false;
    }

    // All queues have committed groups.
    // Merge them into a single warpgroup-level committed group.
    merge_committed_jobs();
    return true;
}

void
tensor_core::throughput_emulator::merge_committed_jobs(){
    tensor_core::wgmma_job new_job(0, 0, wgmma_job::type::WARPGROUP_COMMIT);
    for(int queue_id = 0; queue_id < 4; ++queue_id){
        tensor_core::wgmma_job warp_job = unmerged_jobs[queue_id].front();
        unmerged_jobs[queue_id].pop_front();
        committed_unmerged_jobs_count[queue_id] -= 1;
        assert(committed_unmerged_jobs_count[queue_id] >= 0);

        // wgmma instructions are the same across all 4 warps. So the element size and total muls are the same.
        assert(new_job.element_size_bits == 0 || new_job.element_size_bits == warp_job.element_size_bits);
        assert(new_job.total_muls == 0 || new_job.total_muls == warp_job.total_muls);
        new_job.element_size_bits = warp_job.element_size_bits;
        new_job.total_muls = warp_job.total_muls;
    }

    // figure out the expected complete cycle
    unsigned long long last_post_commit_merged_job_completion_time = 
        p_tensor_core->get_last_post_commit_merged_job_completion_time();
    int cycles_needed = get_cycles_needed_to_complete_job(new_job);
    new_job.expected_complete_cycle = last_post_commit_merged_job_completion_time + cycles_needed;

    post_commit_merged_jobs.push_back(new_job);
    ++post_commit_merged_jobs_count;
}

int
tensor_core::throughput_emulator::get_cycles_needed_to_complete_job(const wgmma_job &job) const{
    // Assume 2048 FP16 muls per cycle, or 32768 "single-bit" muls per cycle
    constexpr int cycle_throughput = 32768; 

    float f_cycles_needed = float(job.total_muls) * job.element_size_bits / cycle_throughput;
    int cycles_needed = int(f_cycles_needed + 0.5f);

    // Empty group -> 1 cycle
    return cycles_needed;
}

unsigned long long
tensor_core::throughput_emulator::get_last_post_commit_merged_job_completion_time() const{
    if(post_commit_merged_jobs.empty()){
        return gpu->gpu_tot_sim_cycle + gpu->gpu_sim_cycle;
    }
    return post_commit_merged_jobs.back().expected_complete_cycle;
}

bool
tensor_core::throughput_emulator::try_complete_jobs(){
    unsigned long long now_cycle = gpu->gpu_tot_sim_cycle + gpu->gpu_sim_cycle;
    if(!post_commit_merged_jobs.empty() 
            && post_commit_merged_jobs.front().expected_complete_cycle <= now_cycle){
        complete_jobs();
        return true;
    }
    return false;
}

void
tensor_core::throughput_emulator::complete_jobs(){
    unsigned long long now_cycle = gpu->gpu_tot_sim_cycle + gpu->gpu_sim_cycle;

    while(!post_commit_merged_jobs.empty()
            && post_commit_merged_jobs.front().expected_complete_cycle <= now_cycle){
        post_commit_merged_jobs.pop_front();
        --post_commit_merged_jobs_count;
        assert(post_commit_merged_jobs_count >= 0);
    }

    // compare committed job count with warp_wait_values[]
    for(int queue_id = 0; queue_id < 4; ++queue_id){
        int committed_job_count = count_committed_jobs(queue_id);
        // This is what the "LE" of WARPGROUP.DEPBAR.LE means
        if(committed_job_count <= warp_wait_values[queue_id]){
            // Later, the warp scheduler will know this warp can be scheduled
            warp_wait_values[queue_id] = WARPGROUP_WAIT_VALUE;
            if(debug){
                printf("[Cycle %llu] tensor_core::throughput_emulator::complete_jobs: "
                    "warpgroup_id:%d, queue_id:%d clears barrier\n", 
                    now_cycle, warpgroup_id, queue_id);
            }
        }
    }

    print_status();
}

int
tensor_core::throughput_emulator::count_committed_jobs(int queue_id) const{
    return committed_unmerged_jobs_count[queue_id] + post_commit_merged_jobs_count;
}

void 
tensor_core::throughput_emulator::print_status() const {
    if(!debug) return;
    
    printf("[Cycle %llu] Throughput Emulator Status:\n", gpu->gpu_tot_sim_cycle + gpu->gpu_sim_cycle);
    printf("  CTA ID: %u", cta_id);
    printf("  Warpgroup ID: %u\n", warpgroup_id);
    for (int i = 0; i < 4; ++i) {
      printf("  Queue %d: ", i);
      printf("committed_unmerged_jobs_count: %d\n", committed_unmerged_jobs_count[i]);
      int idx = 0;
      int job_count = 0;
      for (const auto& job : unmerged_jobs[i]) {
        printf("    [%02d] %s", idx++, job.to_string().c_str());
        job_count++;
        if (job_count % 8 == 0) printf("\n");
      }
      if (job_count % 8 != 0 && job_count > 0) printf("\n");
    }
    printf("  Post-commit merged jobs: post_commit_merged_jobs_count: %d:\n", post_commit_merged_jobs_count);
    int idx = 0;
    for (const auto& job : post_commit_merged_jobs) {
      printf("    [%d] %s\n", idx++, job.to_string().c_str());
    }
    printf("  Warp wait values: {");
    for (int i = 0; i < 4; ++i) {
      printf(" %d", warp_wait_values[i]);
    }
    printf(" }\n");
}