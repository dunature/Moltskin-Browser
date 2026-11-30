// macOS native window chrome & Dock reopen handler for Moltskin.app (Control Panel window only).
//
// 1. Styles the Control Panel NSWindow with a clean Light Aqua transparent titlebar (#f7f8fa)
//    and hidden window title text so macOS Dark Mode never paints a black Chromium --app bar
//    or browser-tab page title next to the traffic lights.
// 2. Fixes upstream Chromium's -[AppController applicationShouldHandleReopen:hasVisibleWindows:]
//    ignoring TYPE_APP (--app=...) windows when clicking the Dock icon.
//
// Loaded ONLY into Moltskin.app (never into fingerprint browser profiles); immediately
// strips DYLD_INSERT_LIBRARIES so child processes do not inherit it.

#import <Cocoa/Cocoa.h>
#import <objc/runtime.h>
#include <mach-o/dyld.h>
#include <spawn.h>
#include <stdlib.h>
#include <string.h>

extern char **environ;

static char *g_exec_path = NULL;
static char *g_user_data_dir = NULL;
static char *g_app_url = NULL;
static char *g_self_dylib_path = NULL;

static void style_panel_nswindow(NSWindow *win) {
  if (!win || win.level != NSNormalWindowLevel) return;
  NSString *clsName = NSStringFromClass([win class]);
  if ([clsName rangeOfString:@"StatusBar"].location != NSNotFound) return;
  NSRect frame = win.frame;
  if (frame.size.width < 240 || frame.size.height < 160) return;

  NSAppearance *aqua = [NSAppearance appearanceNamed:NSAppearanceNameAqua];
  if (aqua && win.appearance != aqua) {
    win.appearance = aqua;
  }
  if (win.titleVisibility != NSWindowTitleHidden) {
    win.titleVisibility = NSWindowTitleHidden;
  }
  if (!win.titlebarAppearsTransparent) {
    win.titlebarAppearsTransparent = YES;
  }
  NSColor *studioBg = [NSColor colorWithSRGBRed:247.0 / 255.0
                                          green:248.0 / 255.0
                                           blue:250.0 / 255.0
                                          alpha:1.0];
  if (![win.backgroundColor isEqual:studioBg]) {
    win.backgroundColor = studioBg;
  }
}

static void sweep_and_style_windows(void) {
  NSAppearance *aqua = [NSAppearance appearanceNamed:NSAppearanceNameAqua];
  if (aqua && [NSApp appearance] != aqua) {
    [NSApp setAppearance:aqua];
  }
  for (NSWindow *win in [NSApp windows]) {
    style_panel_nswindow(win);
  }
}

static BOOL moltskin_reopen(id self, SEL _cmd, NSApplication *app, BOOL hasVisible) {
  NSWindow *visibleTarget = nil;
  NSWindow *miniTarget = nil;

  for (NSWindow *win in [app orderedWindows]) {
    if (win.level != NSNormalWindowLevel) continue;
    NSRect frame = win.frame;
    if (frame.size.width < 240 || frame.size.height < 160) continue;
    style_panel_nswindow(win);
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
  const char *dyld = getenv("DYLD_INSERT_LIBRARIES");
  if (dyld && *dyld) g_self_dylib_path = strdup(dyld);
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

  NSNotificationCenter *nc = [NSNotificationCenter defaultCenter];
  [nc addObserverForName:NSApplicationDidFinishLaunchingNotification
                  object:nil
                   queue:[NSOperationQueue mainQueue]
              usingBlock:^(NSNotification *note) {
                install_reopen_hook();
                sweep_and_style_windows();
                dispatch_after(dispatch_time(DISPATCH_TIME_NOW, (int64_t)(0.25 * NSEC_PER_SEC)),
                               dispatch_get_main_queue(), ^{
                                 sweep_and_style_windows();
                               });
              }];

  for (NSNotificationName name in @[
         NSWindowDidBecomeMainNotification,
         NSWindowDidBecomeKeyNotification,
         NSWindowDidDeminiaturizeNotification
       ]) {
    [nc addObserverForName:name
                    object:nil
                     queue:[NSOperationQueue mainQueue]
                usingBlock:^(NSNotification *note) {
                  if ([note.object isKindOfClass:[NSWindow class]]) {
                    style_panel_nswindow((NSWindow *)note.object);
                  }
                }];
  }
}
