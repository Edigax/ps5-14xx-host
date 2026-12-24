/*
 * PS5 14.xx Host Offline Tile Installer - Main Entry Point
 *
 * Native PS5 ELF that starts a temporary HTTP server on 127.0.0.1:18184,
 * launches the PS5 browser to AppCache the full ps5-14xx-host web app locally,
 * installs the HOST00014 homescreen tile, and exits cleanly.
 */

#include <errno.h>
#include <microhttpd.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/sysctl.h>
#include <unistd.h>

#include "tile_config.h"
#include "http_server.h"
#include "file_registry.h"
#include "inflate.h"
#include "ps5_launcher.h"

static pid_t find_pid(const char *name) {
    int mib[4] = {1, 14, 8, 0};
    pid_t mypid = getpid();
    pid_t pid = -1;
    size_t buf_size;
    uint8_t *buf;

    if (sysctl(mib, 4, 0, &buf_size, 0, 0)) {
        installer_log("[PS5-14XX-TILE] sysctl failed\n");
        return -1;
    }

    if (!(buf = malloc(buf_size))) {
        installer_log("[PS5-14XX-TILE] malloc failed\n");
        return -1;
    }

    if (sysctl(mib, 4, buf, &buf_size, 0, 0)) {
        installer_log("[PS5-14XX-TILE] sysctl failed\n");
        free(buf);
        return -1;
    }

    for (uint8_t *ptr = buf; ptr < (buf + buf_size);) {
        int ki_structsize = *(int *)ptr;
        pid_t ki_pid = *(pid_t *)&ptr[72];
        char *ki_tdname = (char *)&ptr[447];

        ptr += ki_structsize;
        if (!strcmp(name, ki_tdname) && ki_pid != mypid) {
            pid = ki_pid;
        }
    }

    free(buf);
    return pid;
}

extern int sceNetCtlInit(void);
extern int sceUserServiceInitialize(void *);
extern int sceUserServiceGetForegroundUser(int *);

__attribute__((used)) volatile const char tile_version_sig[] =
    "PS514TILE_VER:" TILE_FULL_VERSION;

static void stage_offline_pldmgr(void) {
    char entry_path[128];
    snprintf(entry_path, sizeof(entry_path), "/app/%s/payloads/pldmgr_v0.6.6.elf", TILE_FULL_VERSION);
    const FileEntry *entry = file_registry_find(entry_path);
    if (!entry) {
        installer_log("[PS5-14XX-TILE] Warning: embedded %s not found.\n", entry_path);
        return;
    }

    if (mkdir("/data", 0755) != 0 && errno != EEXIST) {
        installer_log("[PS5-14XX-TILE] mkdir /data failed: %d\n", errno);
        return;
    }
    if (mkdir("/data/ps5-14xx-autoloader", 0755) != 0 && errno != EEXIST) {
        installer_log("[PS5-14XX-TILE] mkdir /data/ps5-14xx-autoloader failed: %d\n", errno);
        return;
    }

    const unsigned char *buf = entry->data;
    size_t len = entry->size;
    unsigned char *decompressed = NULL;

    if (entry->compressed) {
        decompressed = malloc(entry->orig_size);
        if (!decompressed) {
            installer_log("[PS5-14XX-TILE] malloc failed staging offline pldmgr.\n");
            return;
        }
        unsigned long destlen = entry->orig_size;
        unsigned long srclen = entry->size;
        if (puff(decompressed, &destlen, entry->data, &srclen) != 0) {
            free(decompressed);
            installer_log("[PS5-14XX-TILE] puff failed staging offline pldmgr.\n");
            return;
        }
        buf = decompressed;
        len = destlen;
    }

    const char *out_path = "/data/ps5-14xx-autoloader/pldmgr_v0.6.6.elf";
    FILE *fp = fopen(out_path, "wb");
    if (!fp) {
        installer_log("[PS5-14XX-TILE] fopen %s failed: %d\n", out_path, errno);
        free(decompressed);
        return;
    }
    size_t written = fwrite(buf, 1, len, fp);
    fclose(fp);
    free(decompressed);

    if (written == len) {
        chmod(out_path, 0755);
        installer_log("[PS5-14XX-TILE] Staged offline %s (%zu bytes).\n", out_path, len);
    } else {
        installer_log("[PS5-14XX-TILE] Short write staging %s (%zu/%zu).\n", out_path, written, len);
    }
}

int main(void) {
    struct MHD_Daemon *daemon;
    pid_t pid;

    syscall(SYS_thr_set_name, -1, TILE_THREAD_NAME);

    while ((pid = find_pid(TILE_THREAD_NAME)) > 0) {
        if (kill(pid, SIGKILL)) {
            installer_log("[PS5-14XX-TILE] kill failed\n");
            return EXIT_FAILURE;
        }
        sleep(1);
    }

    installer_log("[PS5-14XX-TILE] PS5 14.xx WebKit AutoLoader v%s by Edigax starting on port %d...\n",
                  TILE_FULL_VERSION, TILE_PORT);

    stage_offline_pldmgr();

    int err;
    if ((err = sceNetCtlInit()) == 0) {
        installer_log("[PS5-14XX-TILE] Network Controller initialized.\n");
    } else {
        installer_log("[PS5-14XX-TILE] sceNetCtlInit failed: 0x%08X\n", err);
    }

    int user_prio = 256;
    if ((err = sceUserServiceInitialize(&user_prio)) == 0) {
        installer_log("[PS5-14XX-TILE] User Service initialized.\n");
    } else {
        installer_log("[PS5-14XX-TILE] sceUserServiceInitialize failed: 0x%08X\n", err);
    }

    signal(SIGPIPE, SIG_IGN);
    signal(SIGHUP, SIG_IGN);
    signal(SIGTERM, SIG_IGN);

    daemon = MHD_start_daemon(MHD_USE_INTERNAL_POLLING_THREAD | MHD_USE_DEBUG,
                              TILE_PORT, NULL, NULL, &http_on_request,
                              NULL,
                              MHD_OPTION_THREAD_POOL_SIZE, (unsigned int)8,
                              MHD_OPTION_END);

    if (NULL == daemon) {
        installer_log("[PS5-14XX-TILE] Failed to start HTTP daemon!\n");
        installer_notify("PS5 14.xx WebKit AutoLoader: Error\nHTTP server failed to start");
        return 1;
    }

    installer_log("[PS5-14XX-TILE] Server running. Waiting for the browser to cache offline host...\n");

    int uid = -1;
    char uid_param[32] = "";
    if (sceUserServiceGetForegroundUser(&uid) == 0 && uid > 0) {
        snprintf(uid_param, sizeof(uid_param), "&uid=%08x", (unsigned int)uid);
    }

    char browser_url[256];
    snprintf(browser_url, sizeof(browser_url),
             "http://127.0.0.1:%d/?v=%s%s", TILE_PORT, TILE_FULL_VERSION, uid_param);
    ps5_launch_browser(browser_url);

    int webkit_clear_attempts = 0;

    while (atomic_load(&http_keep_running)) {
        if (atomic_load(&webkit_data_cleared)) {
            atomic_store(&webkit_data_cleared, 0);
            webkit_clear_attempts++;

            if (webkit_clear_attempts <= 1) {
                usleep(500000);
                installer_log("[PS5-14XX-TILE] Re-launching browser after WebKit data clear (attempt %d)...\n",
                              webkit_clear_attempts);
                char retry_url[256];
                snprintf(retry_url, sizeof(retry_url),
                         "http://127.0.0.1:%d/?v=%s%s&retry=1",
                         TILE_PORT, TILE_FULL_VERSION, uid_param);
                ps5_launch_browser(retry_url);
            } else {
                installer_log("[PS5-14XX-TILE] WebKit clear already attempted %d time(s).\n",
                              webkit_clear_attempts);
            }
        }
        usleep(100000);
    }

    if (atomic_load(&install_completed)) {
        installer_notify("PS5 14.xx WebKit AutoLoader v%s by Edigax\nInstalled! Reboot once & launch from Home.", TILE_FULL_VERSION);
    }
    installer_log_wakeup();
    usleep(500000);

    if (daemon)
        MHD_stop_daemon(daemon);

    sleep(1);
    return 0;
}
