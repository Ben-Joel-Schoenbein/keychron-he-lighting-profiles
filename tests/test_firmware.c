/* SPDX-License-Identifier: GPL-2.0-or-later */
#include "he_lighting_core.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static unsigned saves;
static bool save_blob(const uint8_t *blob, size_t length, void *ctx) {
    (void)ctx;
    assert(length == HL_SIZE && hl_validate(blob));
    saves++;
    return true;
}
static void command(hl_state_t *s, uint8_t *r, uint8_t cmd, unsigned offset, unsigned count) {
    r[0] = HL_GROUP; r[1] = cmd; r[2] = 7;
    r[3] = offset & 255; r[4] = offset >> 8; r[5] = count;
    hl_protocol(s, r, 32, save_blob, NULL);
}

int main(int argc, char **argv) {
    assert(argc == 2);
    uint8_t fixture[HL_SIZE], r[32] = {0};
    FILE *f = fopen(argv[1], "rb");
    assert(f && fread(fixture, 1, HL_SIZE, f) == HL_SIZE);
    fclose(f);
    assert(hl_validate(fixture)); /* Python encoder -> C validator */
    hl_state_t s;
    hl_init(&s, NULL);
    uint8_t old[HL_SIZE];
    memcpy(old, s.blob, HL_SIZE);
    command(&s, r, 0, 0, 0);
    assert(!r[30] && !memcmp(r+6, "HELP", 4));
    command(&s, r, 3, 0, 1);
    assert(r[30] == 3 && !saves);
    command(&s, r, 2, 0, 0);
    command(&s, r, 4, 0, 0);
    assert(r[30] == 3 && !memcmp(old, s.blob, HL_SIZE));
    command(&s, r, 3, HL_SIZE-1, 24);
    assert(r[30] == 2); /* no out of bounds writes */
    for (unsigned offset = 0; offset < HL_SIZE; offset += 24) {
        unsigned count = HL_SIZE-offset < 24 ? HL_SIZE-offset : 24;
        memset(r, 0, sizeof(r));
        memcpy(r+6, fixture+offset, count);
        command(&s, r, 3, offset, count);
        assert(!r[30]);
    }
    command(&s, r, 4, 0, 0);
    assert(!r[30] && !memcmp(s.blob, fixture, HL_SIZE) && !saves && s.dirty);
    command(&s, r, 5, 0, 0);
    assert(!r[30] && saves == 1);
    hl_state_t reboot;
    hl_init(&reboot, s.blob);
    assert(!memcmp(reboot.blob, fixture, HL_SIZE));
    assert(!strcmp((const char *)hl_profile(&reboot, 0), "Rainbow"));
    assert(hl_profile(&reboot, 3) == NULL);
    fixture[12] ^= 1;
    hl_init(&reboot, fixture);
    assert(hl_validate(reboot.blob) && !memcmp(reboot.blob, old, HL_SIZE));
    puts("Firmware core: transfer, persistence, reassignment, CRC and bounds checks passed");
    return 0;
}
