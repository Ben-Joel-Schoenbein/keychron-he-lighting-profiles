/* SPDX-License-Identifier: GPL-2.0-or-later */
#pragma once
#include <stdint.h>
#include <stdbool.h>
void hl_qmk_init(void);
void hl_qmk_task(void);
void hl_qmk_invalidate(void);
void hl_qmk_receive(uint8_t *data, uint8_t length);

bool hl_qmk_indicators(void);
