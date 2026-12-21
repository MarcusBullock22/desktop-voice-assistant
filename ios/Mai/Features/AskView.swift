import AVFoundation
import SwiftUI

struct AskView: View {
    @State private var narrator = AVSpeechSynthesizer()
    @AppStorage("speech") private var speech = true
    @EnvironmentObject private var client: Client
    @State private var question = ""
    @State private var answer = ""
    @State private var remember = false
    var body: some View {
        NavigationStack {
            Form {
                TextField("Ask Mai", text: $question, axis: .vertical)
                Toggle("Read answers aloud", isOn: $speech)
                if narrator.isSpeaking { Button("Stop speaking") { narrator.stopSpeaking(at: .immediate) } }
                Toggle("Use saved conversation memory", isOn: $remember)
                Button("Ask using OpenAI") {
                    client.perform {
                        let result: Answer = try await client.request("api/ask", ["question":question,"memory":remember])
                        answer = result.answer
                        if speech { narrator.speak(AVSpeechUtterance(string: answer)) }
                    }
                }.disabled(question.isEmpty || client.busy || client.today?.ai != true)
                Text("Questions use your PC's API key. Charges may apply.").font(.caption)
                Text(answer).textSelection(.enabled)
            }.navigationTitle("Ask Mai")
        }
    }
}
