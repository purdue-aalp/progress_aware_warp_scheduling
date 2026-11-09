/* Author1: Mahmoud Khairy, abdallm@purdue.com - 2019 */
/* Author2: Jason Shen, shen203@purdue.edu - 2019 */

#include <stdint.h>

#include <string>

static __managed__ uint64_t total_dynamic_instr_counter = 0;
static __managed__ uint64_t reported_dynamic_instr_counter = 0;
static __managed__ bool stop_report = false;

/* information collected in the instrumentation function and passed
 * on the channel from the GPU to the CPU */
#define MAX_SRC 5

// Same as InstrType::MAX_CHARS in NVBit 1.7.5
constexpr int MAX_CHARS = 256;
static_assert(MAX_CHARS % 4 == 0, "MAX_CHARS must be a multiple of 4");

typedef enum MyEnum
{
  INST_REGULAR,
  INST_TMA,
} TracerInstrType;


// Support for generic operands
enum generic_operand_type : uint32_t {
  GSB0 = 0,
  GSB1 = 1,
  GSB2 = 2,
  GSB3 = 3,
  GSB4 = 4,
  GSB5 = 5,
  GSB6 = 6,
  GSB7 = 7,
  GSB8 = 8,

  MAX_GENERIC_OPERAND_VALUES = 9,
};

generic_operand_type 
decode_generic_operand_from(const std::string & str);

// Returns all caps
std::string 
encode_generic_operand_to_string(generic_operand_type generic_operand);

typedef struct {
  uint32_t active_mask;
  uint32_t predicate_mask;
  int cta_id_x;
  int cta_id_y;
  int cta_id_z;
  int cluster_cta_id_x;
  int cluster_cta_id_y;
  int cluster_cta_id_z;
  int warpid_tb;
  int warpid_sm;
  int sm_id;
  int opcode_id;
  uint32_t vpc;
  uint32_t line_num;
  TracerInstrType inst_type;
  union {
    // For regular instructions
    struct {
      uint64_t addrs[32];
      bool is_mem;
      int32_t GPRDst;
      int32_t GPRSrcs[MAX_SRC];
      int32_t numSrcs;
      int32_t width;
      uint64_t imm[2];
      uint32_t numImms;
      uint32_t desRegVal[32];
      uint32_t srcRegVals[MAX_SRC][32];
      bool has_generic_operand;
      generic_operand_type generic_operand;
    } regular;
    // For TMA instructions
    struct {
      uint64_t tma_param_handle_ptr;
      uint32_t tma_param_handle_size;
      uint8_t tma_param_handle[128];
    } tma;
  } inst;
} inst_trace_t;
