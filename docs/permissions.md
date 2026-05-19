# macOS Permissions

The toolkit needs one specific macOS permission to work: permission for your terminal app (Terminal, iTerm, etc.) to control Apple Mail. This page walks through what that permission is, why the toolkit needs it, what the dialog looks like, and how to fix it if anything goes wrong.

## Why Apple Mail needs scripting permission

Apple Mail is a desktop app, not a web service. Unlike Gmail, it doesn't have a modern web API that programs can call over the internet. The only way for any program on your Mac to read messages from Apple Mail, write a draft into Drafts, or move messages between folders is **AppleScript** — Apple's built-in scripting language for controlling Mac apps.

The toolkit uses AppleScript (via a command-line tool called `osascript`) to do all its work. So whenever a skill needs to do anything with Mail, it asks AppleScript, and AppleScript asks Mail.

macOS treats "one app controlling another" as a security-sensitive action. The first time the toolkit (running through your terminal) tries to control Apple Mail, macOS pauses everything and asks you to explicitly grant permission. Without that grant, every Mail-related action fails silently. Once you grant it, you never see the dialog again — macOS remembers your answer.

This is the right design. It means a random script you downloaded can't quietly start reading your inbox without you noticing. The toolkit only earns this permission when YOU explicitly approve it.

## What the dialog looks like

The first time the toolkit tries to read Apple Mail, you'll see a dialog box appear on your screen. It looks roughly like this:

> **"Terminal" wants to control "Mail"**
>
> Allowing control will provide access to documents and data in "Mail," and to perform actions within that app.
>
> **Don't Allow** &nbsp;&nbsp;&nbsp;&nbsp; **OK**

(If you're running the toolkit from iTerm instead of Terminal, the dialog will say "iTerm" instead of "Terminal." Same idea.)

**Click OK.**

> _[SCREENSHOT PLACEHOLDER: macOS permission dialog showing "Terminal wants to control Mail.app" with OK / Don't Allow buttons. Caption: "When you see this, click OK."]_

That's it. The toolkit can now read your sent mail (for voice analysis) and save drafts into your Drafts folder. macOS remembers your answer permanently; you won't see the dialog again unless you reset permissions or upgrade macOS to a major new version.

## What to do if you already clicked Don't Allow

No problem — you can fix it in System Settings.

1. Open **System Settings** (Apple menu → System Settings, or System Preferences on older macOS).
2. Click **Privacy & Security** in the sidebar.
3. Scroll down and click **Automation**.
4. You'll see a list of apps that have requested permission to control other apps. Find **Terminal** (or whichever terminal app you used — iTerm2, kitty, Warp, etc.).
5. Underneath Terminal, you'll see the apps it has tried to control. Find **Mail** in that list.
6. **Tick the checkbox** next to Mail.

You're done. The next time you run the toolkit, it'll be allowed to control Mail without re-prompting.

## What to do if the dialog never appeared

A couple of things can cause the dialog to skip itself:

- The toolkit was never actually run (the wizard might have errored out before reaching the voice-analysis step).
- The permission was previously granted on this Mac (e.g., you've run the toolkit before, or another tool — like a backup app — already requested the same permission for Terminal → Mail).

To check whether the permission exists, follow the same steps as above:

1. **System Settings → Privacy & Security → Automation**
2. Find your terminal app in the list.
3. Look for **Mail** underneath it.

If Mail is listed and ticked, you're set. If Mail is listed but unticked, tick it. If Mail isn't listed at all, the permission was never requested — run the wizard again from the same terminal, and the dialog should appear at the voice-analysis step.

## Removing the permission later

If for any reason you want to revoke the permission (you're done with the toolkit, you're handing the Mac to someone else, etc.):

1. **System Settings → Privacy & Security → Automation**
2. Find your terminal app.
3. Untick the box next to Mail.

The toolkit will stop being able to read or write Mail from that moment on. You can re-grant the permission anytime by ticking the box again.

## A note on other permissions

The toolkit does NOT need:

- **Full Disk Access** — it only reads what's inside Apple Mail's own data, which Mail's own scripting permission covers.
- **Contacts access** — it uses email addresses from messages directly, never from the macOS Contacts database.
- **Calendar access** — it doesn't touch your calendar.
- **Network access** — beyond what Apple Mail and Claude Code themselves use, the toolkit doesn't make any network calls of its own.

If any other permission dialog appears while running the toolkit, that's unexpected — please tell Lyndsay so the source of the request can be tracked down.
