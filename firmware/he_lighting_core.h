/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef HE_LIGHTING_CORE_H
#define HE_LIGHTING_CORE_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define HL_SIZE 1120
#define HL_MAX_PROFILES 8
#define HL_EFFECT_COUNT 9
#define HL_SCHEMA 2
#define HL_MAX_ANIMATIONS 4
#define HL_MAX_ZONES 4
#define HL_MAX_FRAMES 6
#define HL_LED_COUNT 105
#define HL_ANIMATIONS_OFFSET 208
#define HL_ANIMATION_SIZE 228
#define HL_ZONE_SIZE 52
#define HL_GROUP 0xB0

typedef struct {
    uint8_t blob[HL_SIZE];
    uint8_t staging[HL_SIZE];
    uint8_t received[(HL_SIZE + 7) / 8];
    bool transaction;
    bool dirty;
} hl_state_t;

typedef bool (*hl_save_fn)(const uint8_t *data, size_t length, void *context);
bool hl_render(const hl_state_t *state, uint8_t he_index, uint32_t elapsed_ms, uint8_t pixels[HL_LED_COUNT][3]);
void hl_defaults(uint8_t *blob);
bool hl_validate(const uint8_t *blob);
void hl_init(hl_state_t *state, const uint8_t *persisted);
void hl_protocol(hl_state_t *state, uint8_t *report, size_t length, hl_save_fn save, void *context);
const uint8_t *hl_profile(const hl_state_t *state, uint8_t he_index);
#endif
