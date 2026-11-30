// macOS Dock reopen handler for Moltskin.app (Control Panel window only).
//
// Upstream Chromium's -[AppController applicationShouldHandleReopen:hasVisibleWindows:]
// intentionally ignores BrowserWindowInterface::TYPE_APP windows (--app=...), causing
// every click on the Moltskin Dock icon to spawn a brand-new tabbed Google New Tab window.
//
// Loaded ONLY into Moltskin.app (never into fingerprint browser profiles); immediately
// strips DYLD_INSERT_LIBRARIES so child processes do not inherit it.

#import <Cocoa/Cocoa.h>
#import <objc/runtime.h>
#include <mach-o/dyld.h>
#include <spawn.h>
#include <stdlib.h>

extern char **environ;

static char *g_exec_path = NULL;
static char *g_user_data_dir = NULL;
static char *g_app_url = NULL;

static BOOL moltskin_reopen(id self, SEL _cmd, NSApplication *app, BOOL hasVisible) {
  NSWindow *visibleTarget = nil;
  NSWindow *miniTarget = nil;

  for (NSWindow *win in [app orderedWindows]) {
    if (win.level != NSNormalWindowLevel) continue;
    NSRect frame = win.frame;
    if (frame.size.width < 240 || frame.size.height < 160) continue;
    if (win.isMiniaturized) {
      if (!miniTarget) miniTarget = win;
    } else if (win.isVisible) {
      visibleTarget = win;
      break;
    }
  }

  if (visibleTarget) {
    [visibleTarget makeKeyAndOrderFront:nil];
    [app activateIgnoringOtherApps:YES];
    return NO;
  }
  if (miniTarget) {
    [miniTarget deminiaturize:nil];
    [app activateIgnoringOtherApps:YES];
    return NO;
  }

  // All windows were closed via Cmd+W while Moltskin.app remained in Dock:
  // ask Chromium's ProcessSingleton to reopen the --app Control Panel window.
  if (g_exec_path && g_user_data_dir && g_app_url) {
    char arg_udd[2048];
    char arg_app[1024];
    snprintf(arg_udd, sizeof(arg_udd), "--user-data-dir=%s", g_user_data_dir);
    snprintf(arg_app, sizeof(arg_app), "--app=%s", g_app_url);
    char *argv[] = {g_exec_path, arg_udd, "--no-first-run", "--no-default-browser-check", arg_app, NULL};
    pid_t pid = 0;
    posix_spawn(&pid, g_exec_path, NULL, NULL, argv, environ);
  }
  return NO;
}

static void install_reopen_hook(void) {
  id delegate = [NSApp delegate];
  if (!delegate) return;
  Class cls = [delegate class];
  SEL sel = @selector(applicationShouldHandleReopen:hasVisibleWindows:);
  Method m = class_getInstanceMethod(cls, sel);
  if (m) {
    method_setImplementation(m, (IMP)moltskin_reopen);
  } else {
    class_addMethod(cls, sel, (IMP)moltskin_reopen, "c@:@c");
  }
}

__attribute__((constructor)) static void moltskin_panel_dock_init(void) {
  unsetenv("DYLD_INSERT_LIBRARIES");

  const char *udd = getenv("MOLTSKIN_PANEL_UDD");
  const char *url = getenv("MOLTSKIN_PANEL_APP_URL");
  if (udd && *udd) g_user_data_dir = strdup(udd);
  if (url && *url) g_app_url = strdup(url);

  uint32_t sz = 0;
  _NSGetExecutablePath(NULL, &sz);
  if (sz > 0) {
    g_exec_path = (char *)malloc(sz + 1);
    if (_NSGetExecutablePath(g_exec_path, &sz) != 0) {
      free(g_exec_path);
      g_exec_path = NULL;
    }
  }

  [[NSNotificationCenter defaultCenter]
      addObserverForName:NSApplicationDidFinishLaunchingNotification
                  object:nil
                   queue:[NSOperationQueue mainQueue]
              usingBlock:^(NSNotification *note) {
                install_reopen_hook();
              }];
}
