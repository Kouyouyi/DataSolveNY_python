#!/bin/bash

set -euo pipefail

# Distributed training configuration
MASTER_ADDR=${MASTER_ADDR:-"127.0.0.1"}
MASTER_PORT=${MASTER_PORT:-$(shuf -i 20001-29999 -n 1)}
NPROC_PER_NODE=${NPROC_PER_NODE:-1}

# DeepSpeed configuration
deepspeed_config=./scripts/zero3.json

# Model configuration
llm=${MODEL_NAME_OR_PATH:-"/home/fit/zhangcs/WORK/cs/kyy/models/Qwen2.5-VL-3B-Instruct"}

# Dataset configuration
datasets=${DATASETS:-"rail_test_100%100"}

# Output configuration
run_name=${RUN_NAME:-"qwen25vl-rail-test-100-lora"}
output_dir=${OUTPUT_DIR:-"./output/rail_test_100_qwen25vl_3b_lora"}

# Training hyperparameters
learning_rate=${LEARNING_RATE:-"2e-5"}
batch_size=${PER_DEVICE_TRAIN_BATCH_SIZE:-1}
eval_batch_size=${PER_DEVICE_EVAL_BATCH_SIZE:-1}
grad_accum_steps=${GRADIENT_ACCUMULATION_STEPS:-8}
num_train_epochs=${NUM_TRAIN_EPOCHS:-5}
model_max_length=${MODEL_MAX_LENGTH:-2048}
max_pixels=${MAX_PIXELS:-50176}
min_pixels=${MIN_PIXELS:-784}

# Training entry point
entry_file=qwenvl/train/train_qwen.py

args="
    --deepspeed ${deepspeed_config} \
    --model_name_or_path ${llm} \
    --dataset_use ${datasets} \
    --data_flatten False \
    --data_packing False \
    --tune_mm_vision False \
    --tune_mm_mlp False \
    --tune_mm_llm True \
    --lora_enable True \
    --lora_r 8 \
    --lora_alpha 16 \
    --lora_dropout 0.0 \
    --bf16 \
    --output_dir ${output_dir} \
    --num_train_epochs ${num_train_epochs} \
    --per_device_train_batch_size ${batch_size} \
    --per_device_eval_batch_size ${eval_batch_size} \
    --gradient_accumulation_steps ${grad_accum_steps} \
    --max_pixels ${max_pixels} \
    --min_pixels ${min_pixels} \
    --eval_strategy no \
    --save_strategy steps \
    --save_steps 100 \
    --save_total_limit 2 \
    --learning_rate ${learning_rate} \
    --weight_decay 0 \
    --warmup_ratio 0.03 \
    --max_grad_norm 1 \
    --lr_scheduler_type cosine \
    --logging_steps 1 \
    --model_max_length ${model_max_length} \
    --gradient_checkpointing True \
    --dataloader_num_workers 4 \
    --run_name ${run_name}"

torchrun --nproc_per_node=${NPROC_PER_NODE} \
         --master_addr=${MASTER_ADDR} \
         --master_port=${MASTER_PORT} \
         ${entry_file} ${args}
