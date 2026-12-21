# Modern Qt 6 QML Best Practices for Visual Studio (MSBuild)

This guide adapts modern Qt 6 and QML best practices specifically for developers using Visual Studio with the native MSBuild engine (`.vcxproj`) and the Qt Visual Studio Tools extension. It has been structured for high performance, strict compile-time safety, seamless C++/QML integration, and clean declarative architecture.

The prescriptive rules live in [SKILL.md](../SKILL.md); this reference explains the rationale, edge cases, benchmarks, and additional conventions behind them.

---

## 1. Project Architecture & Code Generation
While Qt 6 heavily promotes CMake, you can achieve the exact same performance and compilation benefits in Visual Studio using Qt Visual Studio Tools.

- **Ahead-of-Time QML Compilation (`qmlcachegen`), wired explicitly**:
  - Qt VS Tools ships MSBuild rules for moc, uic, and rcc only — there is **no** "QML Compiler" switch in **Qt Project Settings**, and `qmlcachegen` is an internal tool whose CLI carries no stability guarantee.
  - In an MSBuild project, drive it from a dedicated targets file (starter skeleton: [assets/QtQml.targets](../assets/QtQml.targets); pipeline: `QmlTypeInfo` → `QmlCacheGen` → `QmlCacheLoader` → `QmlCompileGenerated`), with command lines captured from Qt's own `qt_add_qml_module` build and re-captured after a Qt upgrade.
  - Empirical benchmarks on 64-bit desktop Release builds with a cold QML disk cache show substantial startup improvements (e.g., reducing `engine.load()` latency from 211 ms → 58 ms, over 3.6× faster). Disable in debug configurations with `/p:QmlAotEnabled=false`.
  - Two things that look plausible but do not work in Qt 6: a loose `.qmlc` placed in a `.qrc` is ignored (AOT output is C++ compiled directly into the binary), and generating the unit-cache loader from *source* paths produces a loader that never matches the `qrc:` URLs the engine loads.
- **Give the linter/compiler type info for C++-registered types**: Types registered from C++ at runtime (such as with `qmlRegisterUncreatableType()`) have no metadata on disk, so `qmllint` and `qmlcachegen` warn about them (reporting hundreds of `[import]`/`[unresolved-type]` findings) and bindings touching them fall back to interpreted bytecode. Run `moc --output-json` + `qmltyperegistrar` during the build to generate a `.qmltypes` file (+ a companion `qmldir`) that is supplied to both tools via `-I`. Ensure model and backend headers carry `QML_ELEMENT`, `QML_UNCREATABLE`, or `QML_SINGLETON` macros. Full mechanics: [qt-tooling-msbuild.md](qt-tooling-msbuild.md) §3.3.
- **Modern QML Module Registration**: Prefer declaring modules with the **Add QML Module…** wizard (right-click the project ▸ **Qt**) rather than hand-editing legacy `.qrc` files; it registers QML types into a named module URI with automated resource tracking. In a project that wires the tooling manually, the `qml.qrc` shown in [qt-tooling-msbuild.md](qt-tooling-msbuild.md) §3.2 is the module's resource file — point `QmlResourceFile` / `--resource` at the wizard-generated `.qrc` or, explicitly, at a hand-authored replacement.
- **Avoid Implicit File Imports**: Always import components using their module URI rather than relying on relative directory lookups (e.g., `import MyProject.Controls` instead of `import "../controls"`).
- **Use Versionless QML Imports in Qt 6**: Omit legacy version numbers in import statements (use `import QtQuick`, `import QtQuick.Controls`, `import MyProject.Module`). Versioned imports (`2.15`, `6.0`, etc.) are a Qt 5 legacy pattern and interfere with Qt 6's module versioning system.
- **Bundle Application Resources via QML Modules**: Bundle application resources through the module's resource system rather than relying on loose files on disk. Qt's resource system embeds images, icons, and QML files into the application binary under standardized namespaces (e.g., `qrc:/qt/qml/ModuleName/`). Keep resource files in the same directory structure as the module to prevent "component not found" errors from mismatched implicit imports.
- **Use Modern QML Tooling (`qmllint`) as a Build Gate**: Wire a `QmlLint` target before compilation (`BeforeTargets="PrepareForBuild"`) so QML errors fail the build; add `-W 0` to gate on warnings too and manage severities in `.qmllint.ini`. Setup and severities: [qt-tooling-msbuild.md](qt-tooling-msbuild.md) §3.1; starter settings: [assets/.qmllint.ini](../assets/.qmllint.ini).
- **Automate Windows Deployment with `windeployqt`**: Running standalone `.exe` binaries outside Visual Studio fails with missing DLL errors (`0xC0000135`). Run `<QtBinDir>\windeployqt.exe --qmldir <project_dir> <path_to_exe>` as a post-build step to copy all required Qt DLLs, plugins, and QML engine modules next to the executable.

---

## 2. Strict Typing, Pragmas & Compilation Optimization
Qt 6 introduces a strict type system and compiler infrastructure (`qmlsc` and `qmltc`) to optimize the runtime pipeline. The prescriptive rules for pragmas, explicit property types, IDs, `required property`, and value types live in [SKILL.md](../SKILL.md); the details below explain why they matter.

- **Why Type-Annotate Functions**: Untyped JavaScript functions are evaluated dynamically at runtime; typed signatures let the compiler generate efficient code for the logic paths:
  ```qml
  // Slow: evaluated dynamically at runtime
  function calculateArea(rect) { return rect.width * rect.height }

  // Fast: fully compiled to C++ bytecode
  function calculateArea(rect: Item): real { return rect.width * rect.height }
  ```
- **Why Prefer Value Types (`Q_GADGET` / `QML_VALUE_TYPE`)**: Value types are stored on the stack, avoid heap allocation and garbage-collection overhead, and provide compile-time type safety with full IDE auto-completion in QML.
- **Singleton Registration Checks**: A `pragma Singleton` QML type must begin with the pragma before imports, its `qmldir` module file must declare `singleton <Type> <Type>.qml`, and it must never also be registered with `qmlRegisterSingletonType()` in C++ (conflicting registration errors).

---

## 3. Declarative Architecture Notes

- **Prefer Declarative Bindings**: Bind properties declaratively to maintain reactivity and compile-time safety; avoid imperative assignments inside signal handlers or `Component.onCompleted`.
- **Don't Store State in Delegates**: A delegate instance is created and destroyed repeatedly as items scroll in and out of view. Any state stored as a plain property on the delegate itself will be silently lost or reset. Store mutable state in the underlying C++ model.
- **Adopt MVVM/MVP**: Let your C++ backend expose pure data properties via `QAbstractListModel` or `Q_PROPERTY`, while your QML UI simply binds to and displays them.

---

## 4. Modern C++ Integration Standards

`rootContext()->setContextProperty()` must not be used in Qt 6: it breaks compile-time type verification, confuses `qmllint`, and impairs tool-assisted refactoring. Expose root-level C++ backend objects as `required property` members on the root QML component and populate them with `QQmlApplicationEngine::setInitialProperties()` (snippet in [SKILL.md](../SKILL.md) §2); lookups stay typed and statically resolvable.

- **Guard All C++ Property Setters Against Redundant Emissions**: Every `Q_PROPERTY` setter in C++ must implement an equality guard before assigning state and emitting change signals:
  ```cpp
  void setStatus(const QString& status) {
      if (_status == status) {
          return;
      }
      _status = status;
      emit statusChanged();
  }
  ```
  *Why:* Emitting change signals when values have not changed triggers event cascades, high CPU usage, and infinite binding loops between C++ and QML.
- **Use `Q_PROPERTY` for State, `Q_INVOKABLE` for Actions**: Expose state parameters via standard `Q_PROPERTY` with matching change notification signals to keep elements natively reactive. Reserve `Q_INVOKABLE` methods or C++ slots for triggering discrete commands, network requests, or complex transactions (e.g., `Backend.submitOrder()`). Do not use invokables merely to update simple state values.
- **Explicit QObject Ownership Between C++ and QML**: When returning a `QObject*` from a C++ method or invokable to QML, always ensure the object has a C++ `QObject` parent or explicitly assign ownership:
  ```cpp
  auto getController() -> MyController* {
      auto* ctrl = new MyController(this); // Explicit C++ parent prevents premature GC
      return ctrl;
  }
  ```
  *Why:* If a `QObject` without a parent is returned to QML, the QML engine assumes `JavaScriptOwnership` and deletes the C++ instance during garbage collection, causing dangling pointers and access violation crashes.
- **Prefer Explicit Interaction Signals over `*Changed` Signals**: Where a control offers both a `valueChanged` signal and an explicit interaction signal (e.g., a Slider's `moved` or a TextField's `textEdited`), prefer the interaction signal for pushing updates back to the backend to avoid event cascades caused by programmatic updates, clamping, or rounding.
- **Thread Safety Across GUI and Worker Threads**: Never manipulate QObjects created on or living in the main GUI/QML thread directly from background worker threads. Transfer data using Qt signals and slots across thread boundaries (`Qt::QueuedConnection`) or post execution via `QMetaObject::invokeMethod(targetObject, [=]() { ... }, Qt::QueuedConnection)`.
- **Isolate Business Logic**: Ensure your C++ implementation remains entirely unaware of layout structures, element IDs, or visual nesting inside the QML tree.

---

## 5. Layouts, Positioning & Visual Performance

- **Avoid Manual Coordinate & Size Arithmetic**:
  - Never position sibling items by chaining arithmetic expressions (e.g., `x: myElement.leftPadding + 23 + 55` or `x: prevItem.x + prevItem.width + 12`).
  - Rely on declarative **Positioners** (`Row`, `Column`, `Grid`, `Flow`), **Anchors**, or **Layouts** (`RowLayout`, `ColumnLayout`, `GridLayout`).
  - *Why:* Manual coordinate math is brittle, breaks upon refactoring or font scaling, and frequently triggers geometry binding loops.
- **Layout Container vs. Delegate Items**:
  - Use `QtQuick.Layouts` for fluid top-level/window views; use anchors to position the layout itself within its non-layout parent.
  - Inside virtualized delegates (`ListView`, `TableView`), avoid heavy `QtQuick.Layouts` because of layout calculation overhead. Instead, use lightweight positioners (`Row`, `Column`) or explicit anchors (`anchors.left: parent.left`, `anchors.verticalCenter: parent.verticalCenter`).
- **Geometry vs. Rendering Animations on Layout-Managed Items**:
  - Animating geometry properties (`x`, `y`, `width`, `height`) directly on children of a `RowLayout`/`ColumnLayout` fails because the layout actively overrides item geometry on each frame.
  - *Rendering animations* (`opacity`, `scale`, `rotation`) do not affect layout calculations and can be animated directly on layout children.
  - *Geometry animations* require wrapping the content in a plain `Item` that provides `Layout.preferredHeight: innerColumn.implicitHeight` and animating geometry on the inner item inside the wrapper:
    ```qml
    Item {
        Layout.fillWidth: true
        Layout.preferredHeight: innerColumn.implicitHeight
        ColumnLayout {
            id: innerColumn
            anchors.left: parent.left
            anchors.right: parent.right
            // Geometry-animated content here
        }
    }
    ```
- **Avoid Hardcoded Sizing**: Stop using static dimensions like `width: 400`. Rely on layouts combined with standard properties like `Layout.fillWidth: true` and `Layout.preferredWidth` to ensure clean responsiveness.
- **Respect Implicit Sizes**: Do not define preferred sizes for items that already provide `implicitWidth` and `implicitHeight`, unless their implicit sizes are unsatisfactory.
- **Asynchronous Image Loading Example**:
  ```qml
  Image {
      source: "qrc:/qt/qml/MyModule/images/large_photo.png"
      asynchronous: true
      sourceSize { width: 120; height: 120 } // Allocates GPU texture only for thumbnail size
  }
  ```
- **Be Careful with Rendering Clips**: Avoid overusing `clip: true` and extreme layer opacity masks unless critically necessary, as they force separate render passes that impact GPU pipelines.
- **Prefer Built-in Controls over Custom Ones**: Base custom controls on cross-platform styles like Basic, Fusion, Imagine, Material, or Universal.
- **Configure Portable Styles in C++ Initialization**: Windows and macOS native styles render using platform APIs and do not support standard `background:` / `contentItem:` customization (producing runtime warnings: `The current style does not support customization of this control`). Set the style to `Basic` or `Fusion` in C++ before initializing `QGuiApplication`:
  ```cpp
  qputenv("QT_QUICK_CONTROLS_STYLE", "Basic");
  QGuiApplication app(argc, argv);
  ```
- **Separate UI Logic from Visual Definitions**: When using Qt Design Studio, edit `.ui.qml` files only in the 2D view for visual parts, and move unsupported logic code to standard `.qml` files.

---

## 6. Resource, Asset & Engine Management

- **Standardize on Module-Relative Resource Paths**: Utilize the modern Qt 6 QML module resource namespace (`qrc:/qt/qml/ModuleName/...`) or module-relative paths (`"images/icon.png"`). Avoid scattered calls to `Qt.resolvedUrl()`.
- **Centralize Styling Singletons**: Group your color schemas, padding constants, and custom font assets inside a dedicated, globally accessible style singleton component:
  ```qml
  // Constants.qml
  pragma Singleton
  import QtQuick

  QtObject {
      readonly property color primaryColor: "#0066CC"
      readonly property int spacingMedium: 12
      readonly property int defaultRadius: 6
  }
  ```

---

## 7. Additional QML Conventions

- **Use Grouped Property Notation**: When setting several properties from the same group, group notation is more readable than repeating the dotted prefix:
  ```qml
  Text {
      text: "Title"
      font { bold: true; italic: true; pixelSize: 20 }
  }
  ```
- **`Text` Styling vs. Typography Effects**: `Text.style` is strictly for dropshadow and 3D outlines (`Text.Outline`, `Text.Raised`, `Text.Sunken`). For strikethrough or underline, use `font.strikeout: true` or `font.underline: true`, not `Text.style`.
- **Omit Brackets for Single List Elements**: If a list property (like `states` or `transitions`) only contains a single element, omit the square brackets `[]` to improve readability:
  ```qml
  states: State { name: "active" }
  ```
- **One Property per Line**: Even for short expressions, declare each property assignment on its own line to keep diffs clean and make bindings easy to scan.
- **Avoid Large JavaScript Files (`.js`) for Shared Logic**: Multi-line `.js` files bypass static type analysis and C++ optimization. Use C++ helper singletons (`QML_SINGLETON`) for shared business logic and algorithmic parsing, keeping inline JavaScript strictly to simple 1-2 line UI expressions.

---

## 8. Scalability, Responsiveness & High-DPI Support

- **Rely on Qt 6 Engine High-DPI Scaling**: Modern Qt 6 handles high-DPI scaling automatically via `devicePixelRatio` and native OS integration. Do not use legacy manual scaling formulas (such as `scaleRatio = width / referenceWidth`), which distort desktop multi-windowing and dynamic resizing.
- **Design Responsive Breakpoints & Adaptive Layouts**: Build responsive UIs that adapt to container dimensions using dynamic layout properties or states:
  ```qml
  GridLayout {
      anchors.fill: parent
      anchors.margins: 16
      rowSpacing: 12
      columnSpacing: 12
      // Automatically reshapes from a row to a column based on aspect ratio
      flow: width > height ? GridLayout.LeftToRight : GridLayout.TopToBottom
  }
  ```
- **Preserve Anchor Containment for Orientation & Layout Transitions**: Keep anchor and layout definitions within the same containing component and animate them using `State` and `AnchorChanges`. Avoid destroying and recreating views via `Loader` during orientation/resize changes, which causes UI stutter, latency, and lost view states.
- **Provide High-DPI Image Variants**: Supply `@2x`, `@3x`, and `@4x` raster variants of icons and images alongside the base asset. Prefer SVG for small icons, or font-based icon sets (e.g., Font Awesome) for UI iconography.
- **Be Mindful of `BorderImage` 9-Slice on High-DPI**: `BorderImage` scales the 8 central grid regions but keeps the 4 corner patches at their exact pixel sizes. On high-DPI displays (e.g., 200% scaling), corners will appear unscaled and disproportionate unless multi-resolution assets (`@2x`, `@3x`) or vector-rendered shapes are supplied.
- **Guard Against Binding Overhead During Resizing**: Avoid complex JavaScript expressions in layout geometry bindings that re-evaluate on every resize frame. Rely on declarative static layout constraints (`Layout.fillWidth: true`, `Layout.preferredWidth`).
- **Load Platform- and Density-Specific Assets**: Use `QQmlFileSelector` to load alternate QML files or assets based on the runtime platform (e.g., an `+android` subfolder), rather than branching on platform checks scattered through application code.
- **Leverage ApplicationWindow Sizing**: When using `ApplicationWindow`, let it automatically calculate the effective size constraints of the actual window based on the size constraints of its content items.

---

## 9. Additional Pitfalls

- **Font Sizing and Accessibility**: Avoid mixing `font.pointSize` and `font.pixelSize` in the same container. Note that while `pixelSize` is easier for rigid UI layouts, `pointSize` natively respects user OS accessibility settings (like text scaling for visually impaired users). Choose one strategy for your app. If using `pointSize`, ensure UI containers use dynamic scaling or anchors rather than fixed pixel dimensions so text doesn't clip on high-DPI or scaled displays.
- **Dynamic Object Creation in Hot Paths**: Avoid calling `Qt.createQmlObject()` or `Component.createObject()` inside frequently evaluated loops, animations, or scroll handlers. Rely on declarative virtualized views (`ListView`, `TableView`) or `Loader` to avoid heap fragmentation and frame drops.
- **Two-Way Binding Loops with Form Inputs**: Synchronizing C++ state with interactive QML controls (such as `TextField` or `SpinBox`) via continuous `*Changed` signals causes infinite feedback loops and cursor-jumping glitches. Always pair C++ setter equality guards with explicit user-commit signals (`textEdited` or `editingFinished`) rather than raw property change signals.
