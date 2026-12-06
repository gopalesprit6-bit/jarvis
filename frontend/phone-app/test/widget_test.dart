import "package:flutter_test/flutter_test.dart";
import "package:shared_preferences/shared_preferences.dart";

import "package:jarvis_app/main.dart";

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  testWidgets("Jarvis home shows chat, toggles and access", (WidgetTester tester) async {
    SharedPreferences.setMockInitialValues(<String, Object>{});
    await tester.pumpWidget(const JarvisApp());
    await tester.pump();
    expect(find.text("Jarvis"), findsWidgets);
    expect(find.text("Say hello to Jarvis."), findsOneWidget);
    expect(find.text("Screen viewing"), findsOneWidget);
    expect(find.text("Camera"), findsOneWidget);
    expect(find.text("Microphone"), findsOneWidget);
    expect(find.text("Access"), findsOneWidget);
    expect(find.text("Talk to Jarvis..."), findsOneWidget);
  });
}
