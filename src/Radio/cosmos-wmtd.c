// SPDX-License-Identifier: MIT
#define _POSIX_C_SOURCE 200809L
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

/* MediaTek common_detect/wmt_detect.h and common_main/linux/wmt_dev.c define this ABI. */
#define GET_SOC_ID _IOR('w', 3, int)
#define SET_SOC_ID _IOW('w', 1, int)
#define INITIALIZE_RADIO _IOR('w', 4, int)
#define SET_TRANSPORT _IOW(0xa0, 5, int)
#define GET_CHIP_INFO _IOR(0xa0, 12, int)
#define SET_PATCH_COUNT _IOW(0xa0, 14, int)
#define SET_PATCH_INFO _IOW(0xa0, 15, char *)
#define BTIF_COMMON_MODE 0x23
#define PATCH_HEADER_BYTES 28
#define PATCH_LIMIT 15

struct firmware_patch {
    uint32_t sequence;
    uint8_t address[4];
    char filename[256];
};

struct patch_catalog {
    struct firmware_patch patches[PATCH_LIMIT];
    unsigned int count;
    unsigned int declared_count;
    bool registered;
};

_Static_assert(sizeof(struct firmware_patch) == 264, "MediaTek patch ABI size");

static int report_error(const char *operation)
{
    fprintf(stderr, "%s: %s\n", operation, strerror(errno));
    return -1;
}

static int initialize_radio(void)
{
    int detector = open("/dev/wmtdetect", O_RDWR | O_CLOEXEC);
    if (detector < 0)
        return report_error("Open radio detector");
    int chip_id = ioctl(detector, GET_SOC_ID, 0);
    int result = -1;
    if (chip_id < 0) {
        report_error("Read radio chip ID");
    } else if (ioctl(detector, SET_SOC_ID, chip_id) < 0) {
        report_error("Select radio chip");
    } else if (ioctl(detector, INITIALIZE_RADIO, chip_id) < 0) {
        report_error("Initialize radio driver");
    } else {
        printf("Radio initialized: MT%04x\n", chip_id);
        result = 0;
    }
    close(detector);
    return result;
}

static int read_patch_header(int directory, const char *filename, uint8_t *header)
{
    int firmware = openat(directory, filename, O_RDONLY | O_CLOEXEC);
    if (firmware < 0)
        return report_error(filename);
    size_t received = 0;
    while (received < PATCH_HEADER_BYTES) {
        ssize_t length = read(firmware, header + received, PATCH_HEADER_BYTES - received);
        if (length < 0 && errno == EINTR)
            continue;
        if (length <= 0) {
            if (length == 0)
                errno = EINVAL;
            close(firmware);
            return report_error(filename);
        }
        received += (size_t)length;
    }
    close(firmware);
    return 0;
}

static int add_matching_patch(
    struct patch_catalog *catalog, int directory, const char *filename, unsigned int firmware_version
)
{
    uint8_t header[PATCH_HEADER_BYTES];
    if (read_patch_header(directory, filename, header) < 0)
        return -1;
    /* The vendor launcher compares the firmware revision's low byte. */
    if (header[23] != (firmware_version & 0xff))
        return 0;
    unsigned int patch_count = header[24] >> 4;
    unsigned int sequence = header[24] & 0x0f;
    if (!patch_count || !sequence || sequence > patch_count || strlen(filename) >= 256) {
        fprintf(stderr, "Invalid firmware patch header: %s\n", filename);
        return -1;
    }
    if (catalog->declared_count && catalog->declared_count != patch_count) {
        fprintf(stderr, "Conflicting firmware patch counts: %s\n", filename);
        return -1;
    }
    struct firmware_patch *patch = &catalog->patches[sequence - 1];
    if (patch->sequence) {
        fprintf(stderr, "Duplicate firmware patch sequence %u: %s\n", sequence, filename);
        return -1;
    }
    catalog->declared_count = patch_count;
    patch->sequence = sequence;
    memcpy(patch->address + 1, header + 25, 3);
    strcpy(patch->filename, filename);
    catalog->count++;
    return 0;
}

static int collect_patches(struct patch_catalog *catalog, const char *firmware_directory, int radio)
{
    int firmware_version = ioctl(radio, GET_CHIP_INFO, 2);
    if (firmware_version < 0)
        return report_error("Read radio firmware revision");
    DIR *directory = opendir(firmware_directory);
    if (!directory)
        return report_error(firmware_directory);
    int result = 0;
    struct dirent *entry;
    errno = 0;
    while ((entry = readdir(directory))) {
        if (strncmp(entry->d_name, "ROMv4_be_patch_", 15))
            continue;
        result = add_matching_patch(catalog, dirfd(directory), entry->d_name, firmware_version);
        if (result < 0)
            break;
        errno = 0;
    }
    if (result == 0 && errno)
        result = report_error("Read firmware directory");
    closedir(directory);
    if (result < 0)
        return result;
    if (!catalog->count || catalog->count != catalog->declared_count) {
        fprintf(stderr, "Incomplete firmware patch set: found %u of %u\n", catalog->count, catalog->declared_count);
        return -1;
    }
    return 0;
}

static int register_patches(struct patch_catalog *catalog, const char *firmware_directory, int radio)
{
    if (catalog->registered)
        return 0;
    *catalog = (struct patch_catalog){0};
    if (collect_patches(catalog, firmware_directory, radio) < 0)
        return -1;
    if (ioctl(radio, SET_PATCH_COUNT, catalog->count) < 0)
        return report_error("Set firmware patch count");
    for (unsigned int index = 0; index < catalog->count; index++) {
        if (ioctl(radio, SET_PATCH_INFO, &catalog->patches[index]) < 0)
            return report_error("Register firmware patch");
    }
    catalog->registered = true;
    printf("Registered %u firmware patches\n", catalog->count);
    return 0;
}

static bool handle_request(const char *request, struct patch_catalog *catalog, const char *directory, int radio)
{
    if (!strcmp(request, "srh_patch"))
        return register_patches(catalog, directory, radio) == 0;
    if (!strcmp(request, "open_stp") || !strcmp(request, "close_stp") || !strcmp(request, "rst_stp"))
        return true; /* BTIF transport is managed by the kernel. */
    fprintf(stderr, "Unsupported radio request: %s\n", request);
    return false;
}

static int serve_requests(int radio, const char *firmware_directory)
{
    struct patch_catalog catalog = {0};
    struct pollfd descriptor = {.fd = radio, .events = POLLIN};
    for (;;) {
        int ready = poll(&descriptor, 1, -1);
        if (ready < 0 && errno == EINTR)
            continue;
        if (ready < 0)
            return report_error("Wait for radio request");
        if (descriptor.revents & (POLLERR | POLLHUP | POLLNVAL)) {
            fprintf(stderr, "Radio device disconnected\n");
            return -1;
        }
        char request[256];
        ssize_t length = read(radio, request, sizeof(request) - 1);
        if (length < 0 && errno == EINTR)
            continue;
        if (length <= 0) {
            if (length == 0)
                errno = EIO;
            return report_error("Read radio request");
        }
        request[length] = '\0';
        bool success = handle_request(request, &catalog, firmware_directory, radio);
        const char *response = success ? "ok" : "fail";
        ssize_t written;
        do {
            written = write(radio, response, strlen(response));
        } while (written < 0 && errno == EINTR);
        if (written != (ssize_t)strlen(response)) {
            if (written >= 0)
                errno = EIO;
            return report_error("Reply to radio driver");
        }
        if (!success)
            return -1;
    }
}

int main(int argc, char **argv)
{
    const char *firmware_directory = "/lib/firmware";
    if (argc == 3 && !strcmp(argv[1], "-p"))
        firmware_directory = argv[2];
    else if (argc != 1) {
        fprintf(stderr, "Usage: %s [-p firmware-directory]\n", argv[0]);
        return EXIT_FAILURE;
    }
    setvbuf(stdout, NULL, _IOLBF, 0);
    if (access("/dev/stpwmt", F_OK) < 0 && initialize_radio() < 0)
        return EXIT_FAILURE;
    int radio = open("/dev/stpwmt", O_RDWR | O_NOCTTY | O_CLOEXEC);
    if (radio < 0) {
        report_error("Open radio control");
        return EXIT_FAILURE;
    }
    int result = ioctl(radio, SET_TRANSPORT, BTIF_COMMON_MODE);
    if (result < 0)
        report_error("Select BTIF transport");
    else
        result = serve_requests(radio, firmware_directory);
    close(radio);
    return result < 0 ? EXIT_FAILURE : EXIT_SUCCESS;
}
