#include "shader.h"
#include "gpu-sim.h"

// only visible in this file
constexpr static bool debug = false;

tensor_core::tensor_core(register_set *result_port,
                         const shader_core_config *config,
                         shader_core_ctx *core, gpgpu_sim *gpu, unsigned issue_reg_id)
    : pipelined_simd_unit(result_port, config, config->max_tensor_core_latency,
                          core, issue_reg_id), gpu(gpu) {
  m_name = "TENSOR_CORE";
}

void tensor_core::issue(register_set &source_reg) {
  bool partition_issue = m_config->sub_core_model && this->is_issue_partitioned();
  warp_inst_t **ready_reg =
      source_reg.get_ready(partition_issue, m_issue_reg_id);
  assert(ready_reg && "simd_function_unit should have indicated has_ready()==true");
  assert(*ready_reg && "remove the printf statement below if this fails");
  
      // m_core->incexecstat((*ready_reg));

  warp_inst_t *inst = *ready_reg;

  if(!inst->m_is_gmma_wait){
    warp_enqueue_job(inst);
  }

  if(inst->m_is_gmma_commit){
    warp_commits_group(inst);
  }

  if(inst->m_is_gmma_wait){
    warp_reaches_wait_group(inst, inst->bar_count);
  }

  (*ready_reg)->op_pipe = TENSOR_CORE__OP;
  m_core->incsfu_stat(m_core->get_config()->warp_size, (*ready_reg)->latency);
  pipelined_simd_unit::issue(source_reg);
}

void tensor_core::active_lanes_in_pipeline() {
  unsigned active_count = pipelined_simd_unit::get_active_lanes_in_pipeline();
  assert(active_count <= m_core->get_config()->warp_size);
  m_core->incsfuactivelanes_stat(active_count);
  m_core->incfuactivelanes_stat(active_count);
  m_core->incfumemactivelanes_stat(active_count);
}

bool tensor_core::warp_waiting_for_group(unsigned warp_id) const {
  // return false;
  unsigned cta_id = m_core->get_warp_cta_id(warp_id);
  unsigned warpgroup_id = warp_id / 4;
  unsigned queue_id = warp_id % 4;
  _cta_id_and_warpgroup_id_pair key{cta_id, warpgroup_id};
  auto it = wgmma_work_queues.find(key);
  if(it != wgmma_work_queues.end()){
    const throughput_emulator &emulator = it->second;
    int committed_job_count = emulator.count_committed_jobs(queue_id);
    // This is what the "LE" of WARPGROUP.DEPBAR.LE means
    return committed_job_count > emulator.warp_wait_values[queue_id];
  } else {assert(false);}
  return false;
}

void tensor_core::allocate_throughput_emulator(unsigned cta_id, unsigned warpgroup_id) {
  _cta_id_and_warpgroup_id_pair key{cta_id, warpgroup_id};
  wgmma_work_queues.emplace(key, throughput_emulator(gpu, this, cta_id, warpgroup_id));
  if(debug){
    printf("tensor_core::allocate_throughput_emulator: cta_id:%d, warpgroup_id:%d\n", cta_id, warpgroup_id);
  }
}

void tensor_core::deallocate_throughput_emulator(unsigned cta_id) {
  for(auto it = wgmma_work_queues.begin(); it != wgmma_work_queues.end();){
    if(it->first.cta_id == cta_id){
      if(debug){
        printf("tensor_core::deallocate_throughput_emulator: cta_id:%d, warpgroup_id:%d\n", cta_id, it->first.warpgroup_id);
      }
      it = wgmma_work_queues.erase(it);
    } else {
      ++it;
    }
  }
}

void tensor_core::update_throughput_emulator_status() {
  for(auto& emulator_pair : wgmma_work_queues) {
    emulator_pair.second.try_complete_jobs();
  }
}

void tensor_core::warp_enqueue_job(warp_inst_t *inst){
  unsigned warp_id = inst->warp_id();
  unsigned cta_id = m_core->get_warp_cta_id(warp_id);
  unsigned warpgroup_id = warp_id / 4;
  unsigned queue_id = warp_id % 4;
  _cta_id_and_warpgroup_id_pair key{cta_id, warpgroup_id};
  auto it = wgmma_work_queues.find(key);
  if(it != wgmma_work_queues.end()){
    it->second.enqueue_pre_commit_job_from_instruction(queue_id, inst);
  } else {assert(false);}

  if(debug){
    printf("tensor_core::issue: warp:%d, dim_m:%d, dim_n:%d, dim_k:%d, elem_size:%d, is_commit:%d, pc:0x%llx\n", 
      inst->warp_id(), 
      inst->m_gmma_M_dim, 
      inst->m_gmma_N_dim, 
      inst->m_gmma_K_dim, 
      inst->m_gmma_element_bits, 
      inst->m_is_gmma_commit, inst->pc);
  }
  it->second.print_status();
}

void tensor_core::warp_commits_group(warp_inst_t *inst){
  unsigned warp_id = inst->warp_id();
  unsigned cta_id = m_core->get_warp_cta_id(warp_id);
  unsigned warpgroup_id = warp_id / 4;
  unsigned queue_id = warp_id % 4;
  _cta_id_and_warpgroup_id_pair key{cta_id, warpgroup_id};
  auto it = wgmma_work_queues.find(key);
  if(it != wgmma_work_queues.end()){
    it->second.commit_jobs(queue_id);
  } else {assert(false);}

  if(debug){
    printf("tensor_core::warp_commits_group: warp:%d, cta:%d, warpgroup:%d, queue:%d\n", 
           warp_id, cta_id, warpgroup_id, queue_id);
  }
  it->second.print_status();
}

void tensor_core::warp_reaches_wait_group(warp_inst_t *inst, int le_count){
  unsigned warp_id = inst->warp_id();
  unsigned cta_id = m_core->get_warp_cta_id(warp_id);
  unsigned warpgroup_id = warp_id / 4;
  unsigned queue_id = warp_id % 4;
  _cta_id_and_warpgroup_id_pair key{cta_id, warpgroup_id};
  auto it = wgmma_work_queues.find(key);
  if(it != wgmma_work_queues.end()){
    it->second.warp_wait_values[queue_id] = le_count;
  } else {assert(false);}

  if(debug){
    printf("tensor_core::warp_reaches_wait_group: warp:%d, cta:%d, warpgroup:%d, queue:%d\n", 
           warp_id, cta_id, warpgroup_id, queue_id);
  }
  it->second.print_status();
}

unsigned long long 
tensor_core::get_last_post_commit_merged_job_completion_time() const{
  unsigned long long now_cycle = gpu->gpu_tot_sim_cycle + gpu->gpu_sim_cycle;
  unsigned long long max_completion_time = now_cycle;
  for(const auto& emulator_pair : wgmma_work_queues){
    const auto& emulator = emulator_pair.second; 
    max_completion_time = std::max(max_completion_time, emulator.get_last_post_commit_merged_job_completion_time());
  }
  return max_completion_time;
}