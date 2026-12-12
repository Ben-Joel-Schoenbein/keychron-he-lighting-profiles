/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef HE_LIGHTING_CORE_H
#define HE_LIGHTING_CORE_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define HL_SIZE 208
#define HL_MAX_PROFILES 8
#define HL_EFFECT_COUNT 8
#define HL_SCHEMA 1
#define HL_GROUP 0xB0

typedef struct {
    uint8_t blob[HL_SIZE];
    uint8_t staging[HL_SIZE];
    uint8_t received[(HL_SIZE + 7) / 8];
    bool transaction;
    bool dirty;
} hl_state_t;

typedef bool (*hl_save_fn)(const uint8_t *data, size_t length, void *context);
void hl_defaults(uint8_t *blob);
bool hl_validate(const uint8_t *blob);
void hl_init(hl_state_t *state, const uint8_t *persisted);
void hl_protocol(hl_state_t *state, uint8_t *report, size_t length, hl_save_fn save, void *context);
const uint8_t *hl_profile(const hl_state_t *state, uint8_t he_index);
#endif
