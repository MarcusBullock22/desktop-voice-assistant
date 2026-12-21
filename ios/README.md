# Native Mai client · development source

The Windows and Safari version is [documented here](../docs/windows.md). This optional SwiftUI target requires macOS, Xcode, XcodeGen and an iOS 17 or newer device. It has been parsed for syntax only. It has not been compiled, signed or device tested.

Run `xcodegen generate` from this directory, open Mai.xcodeproj, select your development team and unique bundle identifier, and enable the HealthKit capability for the app identifier. Run the Mai scheme on a physical device. The app connects only to a private HTTPS .ts.net address. Pair using the current PC key. Its session is ephemeral, so relaunching may require pairing.

The Today tab loads calendar and Daybook data. Steps are read on request and remain on the device. Meals can use keyboard dictation. Confirm an entry in Daybook before choosing whether to write dietary energy to Health. The two operations are separate. The Ask tab uses the paired PC service for questions and device speech for replies.

Trip planning sends the entered starting address and selected event location to Apple's geocoder and MapKit on demand. A local notification uses the returned driving estimate plus ten minutes. Recheck the estimate and reschedule to change it. This is a snapshot, not continuous traffic monitoring. Notifications can fire after leaving the app. The client does not keep a microphone or location service running in the background.
