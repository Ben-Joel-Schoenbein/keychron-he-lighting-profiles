/* SPDX-License-Identifier: GPL-2.0-or-later */
#include "he_lighting_qmk.h"
void keyboard_post_init_user(void) { hl_qmk_init(); }
void housekeeping_task_user(void) { hl_qmk_task(); }
