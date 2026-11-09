_SPINLOOP_RANGE_fp16_b1_h64_q1024_k1024_d128 = (0x12e00, 0x14fff)
_MBARRIER_MAP_fp16_b1_h64_q1024_k1024_d128 = {
    # mma-q
    #0x28400: 32*2,
    0x28400:{
      "type": "full", # full barrier or empty barrier
      "producer_count": 32 * 1,
      "consumer_count": 32 * 1,
    },

    0x28410: {
      "type": "empty",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 1,
    },
    0x28408: {
      "type": "full",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 1,
    },
    0x28418: {
      "type": "empty",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 1,
    },

    # mma-kv
    0x28420: {
      "type": "full",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 1,
    },
    0x28438: {
      "type": "empty",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 1,
    },
    0x28428: {
      "type": "full",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 1,
    },
    0x28440: {
      "type": "empty",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 1,
    },
    0x28430: {
      "type": "full",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 1,
    },
    0x28448: {
      "type": "empty",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 1,
    },

    # mma-s0
    0x28450: {
      "type": "full",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 4,
    },
    0x28458: {
      "type": "empty",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 4,
    },

    # mma-s1
    0x28460: {
      "type": "full",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 4,
    },
    0x28468: {
      "type": "empty",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 4,
    },

    # s0-corr
    0x28470: {
      "type": "full",
      "producer_count": 32 * 4,
      "consumer_count": 32 * 4,
    },
    0x28478: {
      "type": "empty",
      "producer_count": 32 * 4,
      "consumer_count": 32 * 4,
    },

    # s1-corr
    0x28480: {
      "type": "full",
      "producer_count": 32 * 4,
      "consumer_count": 32 * 4,
    },
    0x28488: {
      "type": "empty",
      "producer_count": 32 * 4,
      "consumer_count": 32 * 4,
    },

    # mma-corr
    0x28490: {
      "type": "full",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 4,
    },
    0x284a0: {
      "type": "empty",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 4,
    },
    0x28498: {
      "type": "full",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 4,
    },
    0x284a8: {
      "type": "empty",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 4,
    },
   
    # corr-epi
    0x284b0: {
      "type": "full",
      "producer_count": 32 * 4,
      "consumer_count": 32 * 1,
    },
    0x284c0: {
      "type": "empty",
      "producer_count": 32 * 4,
      "consumer_count": 32 * 1,
    },
    0x284b8: {
      "type": "full",
      "producer_count": 32 * 4,
      "consumer_count": 32 * 1,
    },
    0x284c8: {
      "type": "empty",
      "producer_count": 32 * 4,
      "consumer_count": 32 * 1,
    },

    # s0-s1
    # Don't convert s0-s1 mbarrier instructions. They do not play a role in the
    # performance nor functional correctness. And their trace structure breaks the
    # assumption that SYNCS.PHASECHK.TRY_WAIT is equivalent to BAR.SYNC.DEFER_BLOCKING.
    # 0x284d0: 32*8,
    # 0x284d8: 32*8,
}

_SPINLOOP_RANGE_fp16_b1_h64_q1024_k1024_d64 = (0xd600, 0xed40)
_MBARRIER_MAP_fp16_b1_h64_q1024_k1024_d64 = {
    # mma-q
    #0x14400: 32*2,
    0x14400:{
      "type": "full", # full barrier or empty barrier
      "producer_count": 32 * 1,
      "consumer_count": 32 * 1,
    },

    0x14410: {
      "type": "empty",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 1,
    },
    0x14408: {
      "type": "full",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 1,
    },
    0x14418: {
      "type": "empty",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 1,
    },

    # mma-kv
    0x14420: {
      "type": "full",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 1,
    },
    0x14438: {
      "type": "empty",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 1,
    },
    0x14428: {
      "type": "full",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 1,
    },
    0x14440: {
      "type": "empty",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 1,
    },
    0x14430: {
      "type": "full",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 1,
    },
    0x14448: {
      "type": "empty",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 1,
    },

    # mma-s0
    0x14450: {
      "type": "full",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 4,
    },
    0x14458: {
      "type": "empty",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 4,
    },

    # mma-s1
    0x14460: {
      "type": "full",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 4,
    },
    0x14468: {
      "type": "empty",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 4,
    },

    # s0-corr
    0x14470: {
      "type": "full",
      "producer_count": 32 * 4,
      "consumer_count": 32 * 4,
    },
    0x14478: {
      "type": "empty",
      "producer_count": 32 * 4,
      "consumer_count": 32 * 4,
    },

    # s1-corr
    0x14480: {
      "type": "full",
      "producer_count": 32 * 4,
      "consumer_count": 32 * 4,
    },
    0x14488: {
      "type": "empty",
      "producer_count": 32 * 4,
      "consumer_count": 32 * 4,
    },

    # mma-corr
    0x14490: {
      "type": "full",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 4,
    },
    0x144a0: {
      "type": "empty",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 4,
    },
    0x14498: {
      "type": "full",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 4,
    },
    0x144a8: {
      "type": "empty",
      "producer_count": 32 * 1,
      "consumer_count": 32 * 4,
    },
   
    # corr-epi
    0x144b0: {
      "type": "full",
      "producer_count": 32 * 4,
      "consumer_count": 32 * 1,
    },
    0x144c0: {
      "type": "empty",
      "producer_count": 32 * 4,
      "consumer_count": 32 * 1,
    },
    0x144b8: {
      "type": "full",
      "producer_count": 32 * 4,
      "consumer_count": 32 * 1,
    },
    0x144c8: {
      "type": "empty",
      "producer_count": 32 * 4,
      "consumer_count": 32 * 1,
    },

    # s0-s1
    # Don't convert s0-s1 mbarrier instructions. They do not play a role in the
    # performance nor functional correctness. And their trace structure breaks the
    # assumption that SYNCS.PHASECHK.TRY_WAIT is equivalent to BAR.SYNC.DEFER_BLOCKING.
    # 0x144d0: 32*8,
    # 0x144d8: 32*8,
}