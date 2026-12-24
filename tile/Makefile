PYTHON := python3
SDK ?= $(or $(PS5_PAYLOAD_SDK),/opt/ps5-payload-sdk)
CC := "$(SDK)/bin/prospero-clang"
STRIP := "$(SDK)/bin/prospero-strip"
TARGET := $(SDK)/target

VERSION ?= 1.0.0
COMMON_SRCS := common/app_installer.c common/ps5_launcher.c common/log.c \
               common/notification.c common/inflate.c common/webkit_cleaner.c \
               common/simulate_corrupt.c
SRCS := src/main.c src/http_server.c src/file_registry.c $(COMMON_SRCS)
CFLAGS := -Os -Wall -ffunction-sections -fdata-sections -Iinclude -Icommon "-I$(TARGET)/include"
LDFLAGS := -Wl,--gc-sections
LIBS := "$(TARGET)/lib/libmicrohttpd.a" "-L$(TARGET)/lib" -lpthread \
        -lSceNetCtl -lSceUserService -lSceSystemService -lSceAppInstUtil

ELF := ps5-14xx-webkit-autoloader-v$(VERSION).elf

all: $(ELF)

icons:
	$(PYTHON) tools/gen_icons.py

bundle: icons
	$(PYTHON) tools/gen_tile_bundle.py $(VERSION)

$(ELF): bundle $(SRCS)
	$(CC) $(CFLAGS) $(LDFLAGS) -o $@ $(SRCS) $(LIBS)
	$(STRIP) $@
	$(PYTHON) tools/verify_ps5_elf.py $@

clean:
	rm -rf build $(ELF) include/file_registry.h include/tile_version.h src/file_registry.c assets/icon0.png
