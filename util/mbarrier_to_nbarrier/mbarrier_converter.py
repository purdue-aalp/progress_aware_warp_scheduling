#!/usr/bin/env python3
"""
MBarrier to Named Barrier Converter

Converts MBarrier instructions (SYNCS.ARRIVE, UTCBAR, SYNCS.PHASECHK) to 
named barrier instructions (BAR.ARV, BAR.SYNC.DEFER_BLOCKING) in LZMA-compressed
trace files.
"""

import subprocess
import sys
import re
import os
import mbarrier_map

# Hard-coded configuration as requested
SPINLOOP_RANGE = (0x12e00, 0x14fff)  # PC range for spinloop instructions to remove
MBARRIER_MAP = mbarrier_map._MBARRIER_MAP_fp16_b1_h64_q1024_k1024_d128.copy()

class TraceConverter:
    def __init__(self):
        self.transformed_count = 0
        self.filtered_count = 0
    
    def parse_instruction_line(self, line):
        """Parse an instruction trace line according to trace_parser.cc format"""
        parts = line.strip().split()
        if len(parts) < 5:
            return None
            
        try:
            # Parse according to trace_parser.cc:parse_from_string
            idx = 0
            pc = int(parts[idx], 16)  # PC in hex
            idx += 1
            
            mask = parts[idx]  # mask in hex
            idx += 1
            
            reg_dsts_num = int(parts[idx])  # number of destination registers
            idx += 1
            
            # Skip destination registers
            for i in range(reg_dsts_num):
                if idx >= len(parts):
                    return None
                idx += 1
            
            opcode = parts[idx]  # instruction opcode
            idx += 1
            
            if idx >= len(parts):
                return None
            reg_srcs_num = int(parts[idx])  # number of source registers
            idx += 1
            
            # Skip source registers
            for i in range(reg_srcs_num):
                if idx >= len(parts):
                    return None
                idx += 1
                
            if idx >= len(parts):
                return None
            mem_width = int(parts[idx])  # memory width
            idx += 1
            
            address_mode = None
            mbarrier_addr = None
            
            # Parse memory address information if present
            if idx < len(parts) and mem_width > 0:
                address_mode = int(parts[idx])
                idx += 1
                
                # Extract mbarrier address based on address mode
                if address_mode == 1 and idx < len(parts):  # base_stride mode
                    mbarrier_addr = int(parts[idx], 16)
                elif address_mode == 0:  # list_all mode - skip individual addresses
                    # In list_all mode, addresses follow for each thread
                    pass
                elif address_mode == 2:  # base_delta mode
                    if idx < len(parts):
                        mbarrier_addr = int(parts[idx], 16)
            
            return {
                'pc': pc,
                'mask': mask,
                'reg_dsts_num': reg_dsts_num,
                'opcode': opcode,
                'reg_srcs_num': reg_srcs_num,
                'mem_width': mem_width,
                'address_mode': address_mode,
                'mbarrier_addr': mbarrier_addr,
                'parts': parts
            }
        except (ValueError, IndexError):
            return None

    def is_spinloop_instruction(self, pc):
        """Check if PC is in spinloop range to be removed"""
        return SPINLOOP_RANGE[0] <= pc <= SPINLOOP_RANGE[1]

    def is_mbarrier_arrive(self, opcode):
        """Check if instruction is mbarrier arrive operation"""
        return 'SYNCS.ARRIVE' in opcode or 'UTCBAR' in opcode

    def is_mbarrier_wait(self, opcode):
        """Check if instruction is mbarrier wait operation"""
        return 'SYNCS.PHASECHK' in opcode

    def is_syncs_exch(self, opcode):
        """Check if instruction is SYNCS.EXCH operation"""
        return 'SYNCS.EXCH' in opcode

    def extract_mbarrier_address_from_line(self, line):
        """Extract mbarrier address from the instruction line using regex"""
        # Look for hex address in the line (addresses typically start with 0x)
        hex_matches = re.findall(r'0x[0-9a-fA-F]+', line)
        for hex_str in hex_matches:
            addr = int(hex_str, 16)
            if addr in MBARRIER_MAP:
                return addr
        return None

    def transform_mbarrier_instruction(self, line, parsed):
        """Transform mbarrier instruction to named barrier instruction"""
        opcode = parsed['opcode']
        
        # Extract mbarrier address (try parsed address first, then regex)
        mbarrier_addr = parsed.get('mbarrier_addr')
        if mbarrier_addr is None or mbarrier_addr not in MBARRIER_MAP:
            mbarrier_addr = self.extract_mbarrier_address_from_line(line)
        
        if mbarrier_addr is None or mbarrier_addr not in MBARRIER_MAP:
            print(f"Warning: Could not find mbarrier address in line: {line[:100]}...", file=sys.stderr)
            return line  # Return unchanged
        
        mbarrier_info = MBARRIER_MAP[mbarrier_addr]
        thread_count = mbarrier_info["producer_count"] + mbarrier_info["consumer_count"]
        
        # Determine new opcode
        if self.is_mbarrier_arrive(opcode):
            new_opcode = 'BAR.ARV'
        elif self.is_mbarrier_wait(opcode):
            new_opcode = 'BAR.SYNC.DEFER_BLOCKING'
        else:
            return line  # Unknown mbarrier type
        
        # Build new instruction line according to expected output format
        # Format: PC mask reg_dsts_num opcode reg_srcs_num additional_field mem_width barrier_id thread_count
        new_parts = [
            parsed['parts'][0],  # PC (keep original)
            'ffffffff',          # mask (all threads active)
            '0',                 # reg_dsts_num (no destination)
            new_opcode,          # new opcode
            '0',                 # reg_srcs_num (no sources)
            '0',                 # memory width
            '2',                 # immediate numbers
            str(mbarrier_addr),  # barrier_id (decimal for immediate field)
            str(thread_count),    # thread_count
            "0",                  # generic_operand_num
            "NoVal"
        ]
        
        return ' '.join(new_parts)

    def generate_additional_bar_arv(self, mbarrier_addr, mbarrier_info, active_mask):
        """Generate additional BAR.ARV instructions for empty mbarriers"""
        consumer_count = mbarrier_info["consumer_count"]
        total_threads = mbarrier_info["producer_count"] + mbarrier_info["consumer_count"]
        
        if consumer_count == 0:
            return []
        
        # Calculate number of full 32-thread instructions and remainder
        full_instructions = consumer_count // 32
        remainder_threads = consumer_count % 32
        
        # Generate the BAR.ARV instructions
        additional_instructions = []
        
        # Generate full 32-thread instructions
        for i in range(full_instructions):
            bar_arv_parts = [
                "0000",              # PC (dummy value)
                "ffffffff",          # mask (all 32 threads active)
                '0',                 # reg_dsts_num (no destination)
                'BAR.ARV',           # opcode
                '0',                 # reg_srcs_num (no sources)
                '0',                 # memory width
                '2',                 # number of immediates
                str(mbarrier_addr),  # barrier_id (decimal)
                str(total_threads),  # thread_count
                "0",                 # generic_operand_num
                "NoVal"
            ]
            additional_instructions.append(' '.join(bar_arv_parts))
        
        # Generate the partial instruction for remaining threads
        if remainder_threads > 0:
            # Create mask with only the first 'remainder_threads' bits set
            partial_mask = (1 << remainder_threads) - 1  # e.g., for 4 threads: 0b1111
            partial_mask_hex = f"{partial_mask:08x}"     # Convert to 8-digit hex
            
            bar_arv_parts = [
                "0000",              # PC (dummy value)
                partial_mask_hex,    # mask (only remainder_threads bits set)
                '0',                 # reg_dsts_num (no destination)
                'BAR.ARV',           # opcode
                '0',                 # reg_srcs_num (no sources)
                '0',                 # memory width
                '2',                 # number of immediates
                str(mbarrier_addr),  # barrier_id (decimal)
                str(total_threads),  # thread_count
                "0",                 # generic_operand_num
                "NoVal"
            ]
            additional_instructions.append(' '.join(bar_arv_parts))
        
        return additional_instructions

    def process_line(self, line):
        """Process a single line and return a list of result lines"""
        line = line.rstrip('\n\r')
        
        # Pass through non-instruction lines (metadata, comments, etc.)
        if (not line or line.startswith('#') or line.startswith('-') or 
            line.startswith('warp') or line.startswith('thread') or 
            line.startswith('insts') or line.startswith('Val')):
            return [line]
        
        # Try to parse as instruction line
        parsed = self.parse_instruction_line(line)
        if parsed is None:
            # Not a recognizable instruction, pass through
            return [line]
        
        # Filter out spinloop instructions
        if self.is_spinloop_instruction(parsed['pc']):
            self.filtered_count += 1
            return []  # Signal to skip this line
        
        opcode = parsed['opcode']
        
        # Handle SYNCS.EXCH instructions
        if self.is_syncs_exch(opcode):
            result_lines = [line]  # Keep original SYNCS.EXCH
            
            # Extract mbarrier address and check type
            mbarrier_addr = parsed.get('mbarrier_addr')
            if mbarrier_addr is None:
                mbarrier_addr = self.extract_mbarrier_address_from_line(line)
            
            if mbarrier_addr is not None and mbarrier_addr in MBARRIER_MAP:
                mbarrier_info = MBARRIER_MAP[mbarrier_addr]
                if mbarrier_info["type"] == "empty":
                    # Generate additional BAR.ARV instructions
                    additional_lines = self.generate_additional_bar_arv(
                        mbarrier_addr, mbarrier_info, parsed['mask']
                    )
                    result_lines.extend(additional_lines)
                    self.transformed_count += len(additional_lines)
            
            return result_lines
        
        # Transform mbarrier instructions (existing workflow)
        elif self.is_mbarrier_arrive(opcode) or self.is_mbarrier_wait(opcode):
            self.transformed_count += 1
            return [self.transform_mbarrier_instruction(line, parsed)]
        else:
            # Regular instruction, pass through unchanged
            return [line]

    def get_output_filename(self, input_file, output_file=None):
        """Determine output filename with appropriate extension"""
        if output_file:
            return output_file
        
        # Auto-generate output filename with same compression as input
        if input_file.endswith('trace.xz'):
            return input_file.replace('trace.xz', 'converted_trace.xz')
        elif input_file.endswith('traceg.xz'):
            return input_file.replace('traceg.xz', 'converted_traceg.xz')
        else:
            raise ValueError(f"Unsupported input file: {input_file}")

    def process_trace_file(self, input_file, output_file=None):
        """Process the trace file, converting mbarrier instructions"""
        output_file = self.get_output_filename(input_file, output_file)
        
        # Determine compression format
        input_is_compressed = input_file.endswith('.xz')
        output_is_compressed = output_file.endswith('.xz')
        
        # Setup input stream
        if input_is_compressed:
            # Use xz to decompress LZMA file
            input_process = subprocess.Popen(['xz', '-dc', input_file], 
                                           stdout=subprocess.PIPE, 
                                           stderr=subprocess.PIPE, 
                                           text=True)
            input_stream = input_process.stdout
        else:
            # Regular file
            input_stream = open(input_file, 'r')
        
        # Setup output stream
        if output_is_compressed:
            # Use xz to compress output
            output_process = subprocess.Popen(['xz', '-1', '-T0'], 
                                            stdin=subprocess.PIPE, 
                                            stdout=open(output_file, 'wb'),
                                            stderr=subprocess.PIPE, 
                                            text=True)
            output_stream = output_process.stdin
        else:
            # Regular file
            output_stream = open(output_file, 'w')
        
        try:
            line_count = 0
            
            # Stream processing: read line by line, process, write immediately
            for line in input_stream:
                line_count += 1
                
                processed_lines = self.process_line(line)
                
                # Skip filtered lines (empty list)
                if not processed_lines:
                    continue
                
                # Write processed lines
                for processed_line in processed_lines:
                    output_stream.write(processed_line + '\n')
                output_stream.flush()  # Ensure immediate write
            
            print(f"Processing complete:", file=sys.stderr)
            print(f"  Total lines processed: {line_count}", file=sys.stderr)
            print(f"  MBarrier instructions transformed: {self.transformed_count}", file=sys.stderr)
            print(f"  Spinloop instructions filtered: {self.filtered_count}", file=sys.stderr)
                
        finally:
            # Clean up streams
            if input_is_compressed:
                input_process.stdout.close()
                input_process.wait()
            else:
                input_stream.close()
            
            if output_is_compressed:
                output_stream.close()
                output_process.wait()
            else:
                output_stream.close()

def main():
    if len(sys.argv) < 2 or len(sys.argv) > 3:
        print("Usage: python mbarrier_converter.py <input_trace_file> [output_trace_file]", file=sys.stderr)
        print("       Input can be .xz (LZMA compressed) or .traceg (uncompressed)", file=sys.stderr)
        print("       If output file not specified, auto-generates with same compression as input", file=sys.stderr)
        print("", file=sys.stderr)
        print("Hard-coded configuration:", file=sys.stderr)
        print(f"  Spinloop PC range: 0x{SPINLOOP_RANGE[0]:x} - 0x{SPINLOOP_RANGE[1]:x}", file=sys.stderr)
        print(f"  MBarrier mappings:", file=sys.stderr)
        for addr, info in MBARRIER_MAP.items():
            total_threads = info["producer_count"] + info["consumer_count"]
            print(f"    0x{addr:x} -> {total_threads} threads (P:{info['producer_count']} + C:{info['consumer_count']})", file=sys.stderr)
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) == 3 else None
    
    if not os.path.exists(input_file):
        print(f"Error: Input file '{input_file}' does not exist", file=sys.stderr)
        sys.exit(1)
    
    converter = TraceConverter()
    
    try:
        converter.process_trace_file(input_file, output_file)
        actual_output = converter.get_output_filename(input_file, output_file)
        print(f"Successfully converted '{input_file}' to '{actual_output}'", file=sys.stderr)
    except Exception as e:
        print(f"Error processing trace file: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == '__main__':
    main() 