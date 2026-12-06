import "dart:convert";

import "package:file_picker/file_picker.dart";
import "package:flutter/material.dart";
import "package:http/http.dart" as http;
import "package:shared_preferences/shared_preferences.dart";

void main() {
  runApp(const JarvisApp());
}

class JarvisApp extends StatelessWidget {
  const JarvisApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: "Jarvis",
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: Colors.teal),
        useMaterial3: true,
      ),
      home: const JarvisHomePage(),
    );
  }
}

class ChatMessage {
  const ChatMessage({required this.role, required this.text, this.model = ""});
  final String role;
  final String text;
  final String model;
}

class JarvisHomePage extends StatefulWidget {
  const JarvisHomePage({super.key});

  @override
  State<JarvisHomePage> createState() => _JarvisHomePageState();
}

class _JarvisHomePageState extends State<JarvisHomePage> {
  static const String defaultServerUrl = "http://100.93.112.50:8002";

  String _serverUrl = defaultServerUrl;
  final TextEditingController _inputController = TextEditingController();
  final TextEditingController _urlController = TextEditingController();
  final TextEditingController _blockController = TextEditingController();
  final List<ChatMessage> _messages = <ChatMessage>[];
  bool _screenViewing = true;
  bool _camera = true;
  bool _mic = true;
  List<String> _blockedApps = <String>[];
  String _accessNote = "";
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    _loadServerUrl();
  }

  Future<void> _loadServerUrl() async {
    final SharedPreferences prefs = await SharedPreferences.getInstance();
    final String saved = prefs.getString("server_url") ?? defaultServerUrl;
    setState(() {
      _serverUrl = saved;
      _urlController.text = saved;
    });
    await _refreshAll();
  }

  Future<void> _saveServerUrl() async {
    final String url = _urlController.text.trim();
    if (url.isEmpty) {
      return;
    }
    final SharedPreferences prefs = await SharedPreferences.getInstance();
    await prefs.setString("server_url", url);
    setState(() {
      _serverUrl = url;
    });
    if (mounted) {
      Navigator.of(context).pop();
    }
    await _refreshAll();
  }

  Uri _api(String path) {
    return Uri.parse("$_serverUrl$path");
  }

  void _showMessage(String text) {
    if (!mounted) {
      return;
    }
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(text)),
    );
  }

  Future<void> _refreshAll() async {
    await _refreshSettings();
    await _refreshAccess();
  }

  Future<void> _refreshSettings() async {
    try {
      final http.Response res = await http.get(_api("/api/settings"));
      if (res.statusCode == 200) {
        final Map<String, dynamic> data = jsonDecode(res.body) as Map<String, dynamic>;
        setState(() {
          _screenViewing = data["screen_viewing"] == true;
          _camera = data["camera"] == true;
          _mic = data["mic"] == true;
        });
      }
    } catch (e) {
      _showMessage("Could not reach Jarvis at $_serverUrl");
    }
  }

  Future<void> _refreshAccess() async {
    try {
      final http.Response res = await http.get(_api("/api/access"));
      if (res.statusCode == 200) {
        final Map<String, dynamic> data = jsonDecode(res.body) as Map<String, dynamic>;
        final List<dynamic> blocked = data["blocked_apps"] as List<dynamic>? ?? <dynamic>[];
        setState(() {
          _blockedApps = blocked.map((dynamic e) => e.toString()).toList();
          _accessNote = (data["note"] ?? "").toString();
        });
      }
    } catch (e) {
      // Access is optional; settings already reports connection problems.
    }
  }

  Future<void> _toggleSetting(String key, bool value) async {
    try {
      final http.Response res = await http.post(
        _api("/api/settings"),
        headers: <String, String>{"Content-Type": "application/json"},
        body: jsonEncode(<String, dynamic>{
          "screen_viewing": key == "screen_viewing" ? value : _screenViewing,
          "camera": key == "camera" ? value : _camera,
          "mic": key == "mic" ? value : _mic,
        }),
      );
      if (res.statusCode == 200) {
        await _refreshSettings();
      } else {
        _showMessage("Setting could not be saved.");
      }
    } catch (e) {
      _showMessage("Could not reach Jarvis at $_serverUrl");
    }
  }

  Future<void> _sendMessage() async {
    final String text = _inputController.text.trim();
    if (text.isEmpty || _busy) {
      return;
    }
    _inputController.clear();
    setState(() {
      _messages.add(ChatMessage(role: "user", text: text));
      _busy = true;
    });
    try {
      final http.Response res = await http.post(
        _api("/api/chat"),
        headers: <String, String>{"Content-Type": "application/json"},
        body: jsonEncode(<String, dynamic>{"message": text}),
      );
      if (res.statusCode == 200) {
        final Map<String, dynamic> data = jsonDecode(res.body) as Map<String, dynamic>;
        setState(() {
          _messages.add(ChatMessage(
            role: "jarvis",
            text: (data["reply"] ?? "").toString(),
            model: (data["model"] ?? "").toString(),
          ));
        });
      } else {
        setState(() {
          _messages.add(const ChatMessage(role: "jarvis", text: "Jarvis did not answer. Check the server and try again."));
        });
      }
    } catch (e) {
      setState(() {
        _messages.add(ChatMessage(role: "jarvis", text: "Could not reach Jarvis at $_serverUrl"));
      });
    }
    setState(() {
      _busy = false;
    });
  }

  Future<void> _uploadFile() async {
    final List<PlatformFile> files = await FilePicker.pickFiles();
    if (files.isEmpty) {
      return;
    }
    final String? pickedPath = files.first.path;
    if (pickedPath == null) {
      return;
    }
    final String path = pickedPath;
    try {
      final http.MultipartRequest request = http.MultipartRequest("POST", _api("/api/upload"));
      request.files.add(await http.MultipartFile.fromPath("file", path));
      final http.StreamedResponse streamed = await request.send();
      final http.Response res = await http.Response.fromStream(streamed);
      if (res.statusCode == 200) {
        final Map<String, dynamic> data = jsonDecode(res.body) as Map<String, dynamic>;
        _showMessage("Uploaded ${data["filename"]} (${data["size"]} bytes).");
      } else {
        _showMessage("Upload failed.");
      }
    } catch (e) {
      _showMessage("Could not reach Jarvis at $_serverUrl");
    }
  }

  Future<void> _blockApp() async {
    final String name = _blockController.text.trim();
    if (name.isEmpty) {
      return;
    }
    _blockController.clear();
    await _setBlocked(name, true);
  }

  Future<void> _setBlocked(String name, bool block) async {
    try {
      final http.Response res = await http.post(
        _api(block ? "/api/access/block" : "/api/access/unblock"),
        headers: <String, String>{"Content-Type": "application/json"},
        body: jsonEncode(<String, dynamic>{"app": name}),
      );
      if (res.statusCode == 200) {
        await _refreshAccess();
      } else {
        _showMessage("Could not update the blocked list.");
      }
    } catch (e) {
      _showMessage("Could not reach Jarvis at $_serverUrl");
    }
  }

  void _showServerDialog() {
    showDialog<void>(
      context: context,
      builder: (BuildContext dialogContext) {
        return AlertDialog(
          title: const Text("Jarvis server"),
          content: TextField(
            controller: _urlController,
            decoration: const InputDecoration(
              labelText: "Server URL",
              hintText: "http://100.93.112.50:8002",
            ),
          ),
          actions: <Widget>[
            TextButton(
              onPressed: () => Navigator.of(dialogContext).pop(),
              child: const Text("Cancel"),
            ),
            TextButton(
              onPressed: _saveServerUrl,
              child: const Text("Save"),
            ),
          ],
        );
      },
    );
  }

  Widget _buildMessage(ChatMessage message) {
    final bool isUser = message.role == "user";
    return Align(
      alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
      child: Container(
        margin: const EdgeInsets.symmetric(vertical: 4, horizontal: 8),
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: isUser ? Colors.teal.shade100 : Colors.grey.shade200,
          borderRadius: BorderRadius.circular(12),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: <Widget>[
            Text(message.text),
            if (message.model.isNotEmpty)
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Text(
                  "via ${message.model}",
                  style: const TextStyle(fontSize: 11, color: Colors.grey),
                ),
              ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text("Jarvis"),
        actions: <Widget>[
          IconButton(
            icon: const Icon(Icons.upload_file),
            tooltip: "Upload a file",
            onPressed: _uploadFile,
          ),
          IconButton(
            icon: const Icon(Icons.settings),
            tooltip: "Server settings",
            onPressed: _showServerDialog,
          ),
        ],
      ),
      body: Column(
        children: <Widget>[
          Card(
            margin: const EdgeInsets.all(8),
            child: Column(
              children: <Widget>[
                SwitchListTile(
                  title: const Text("Screen viewing"),
                  value: _screenViewing,
                  onChanged: (bool value) => _toggleSetting("screen_viewing", value),
                ),
                SwitchListTile(
                  title: const Text("Camera"),
                  value: _camera,
                  onChanged: (bool value) => _toggleSetting("camera", value),
                ),
                SwitchListTile(
                  title: const Text("Microphone"),
                  value: _mic,
                  onChanged: (bool value) => _toggleSetting("mic", value),
                ),
              ],
            ),
          ),
          Card(
            margin: const EdgeInsets.symmetric(horizontal: 8),
            child: ExpansionTile(
              title: const Text("Access"),
              subtitle: Text(_blockedApps.isEmpty ? "Nothing blocked" : "${_blockedApps.length} app(s) blocked"),
              children: <Widget>[
                if (_accessNote.isNotEmpty)
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
                    child: Text(_accessNote),
                  ),
                ..._blockedApps.map((String app) => ListTile(
                      title: Text(app),
                      trailing: TextButton(
                        onPressed: () => _setBlocked(app, false),
                        child: const Text("Unblock"),
                      ),
                    )),
                Padding(
                  padding: const EdgeInsets.all(8),
                  child: Row(
                    children: <Widget>[
                      Expanded(
                        child: TextField(
                          controller: _blockController,
                          decoration: const InputDecoration(
                            labelText: "App name to block",
                            hintText: "e.g. WhatsApp",
                          ),
                        ),
                      ),
                      TextButton(
                        onPressed: _blockApp,
                        child: const Text("Block"),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          Expanded(
            child: _messages.isEmpty
                ? const Center(
                    child: Text("Say hello to Jarvis."),
                  )
                : ListView.builder(
                    itemCount: _messages.length,
                    itemBuilder: (BuildContext context, int index) {
                      return _buildMessage(_messages[index]);
                    },
                  ),
          ),
          Padding(
            padding: const EdgeInsets.all(8),
            child: Row(
              children: <Widget>[
                Expanded(
                  child: TextField(
                    controller: _inputController,
                    decoration: const InputDecoration(
                      hintText: "Talk to Jarvis...",
                      border: OutlineInputBorder(),
                    ),
                    onSubmitted: (_) => _sendMessage(),
                  ),
                ),
                const SizedBox(width: 8),
                IconButton(
                  icon: const Icon(Icons.send),
                  tooltip: "Send",
                  onPressed: _sendMessage,
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  @override
  void dispose() {
    _inputController.dispose();
    _urlController.dispose();
    _blockController.dispose();
    super.dispose();
  }
}
