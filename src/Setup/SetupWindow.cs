using System.Globalization;
using Terminal.Gui;

public sealed class SetupWindow : Window
{
    private readonly TextField fontSizeInput;
    private readonly CosmoComboBox nerdFontInput = new() { X = 22, Y = 1, Width = 40, Height = 10 };
    private IReadOnlyList<NerdFontRelease> fonts;
    private readonly TextField calibreUrlInput;
    private readonly CheckBox smsInput;
    private readonly CheckBox wifiEnabledInput;
    private readonly CosmoComboBox wifiProfileInput = new() { X = 22, Y = 3, Width = 45, Height = 10 };
    private readonly IReadOnlyList<NetworkProfile> wifiProfiles;
    private readonly RadioGroup themeInput;
    private readonly CosmoComboBox keyboardLayoutInput;
    private readonly IReadOnlyList<KeyboardLayout> keyboardLayouts;
    private readonly TextField hostnameInput;
    private readonly TextField usernameInput;
    private readonly CosmoComboBox timezoneInput;
    private readonly IReadOnlyList<string> timezones;
    private readonly TextField passwordInput = CreateTextInput("", 5, secret: true);
    private readonly TextField passwordConfirmationInput = CreateTextInput("", 7, secret: true);
    private readonly CheckBox autoLoginInput;
    private readonly CheckBox discordInput;
    private readonly CheckBox emailInput;
    private readonly CheckBox readerInput;
    private readonly CheckBox budgetingInput;
    private readonly CheckBox calculatorInput;
    private readonly TabView tabs;
    private readonly TabView.Tab[] pages;
    private readonly Action<Preferences, string> submit;

    public SetupWindow(Preferences preferences, string section, Action<Preferences, string> submit)
        : base("CosmOS — first steps")
    {
        this.submit = submit;
        var savedFont = new NerdFontRelease
        (
            preferences.NerdFont, preferences.NerdFontVersion, preferences.NerdFontChecksum
        );
        fonts = NerdFonts.ReadCatalog()
            .Where(font => font.Asset != preferences.NerdFont)
            .Append(savedFont)
            .OrderBy(font => font.Asset)
            .ToList();
        calibreUrlInput = CreateTextInput(preferences.CalibreUrl, 1);
        calibreUrlInput.Width = 50;
        smsInput = CreateApplicationToggle("SMS (reserved)", preferences.EnableSms, 9);
        wifiEnabledInput = new CheckBox("Enable Wi-Fi", preferences.WifiEnabled) { X = 1, Y = 1 };
        wifiProfiles = NetworkProfiles.ReadSavedWifi();
        wifiProfileInput.SetSource(new[] { "Automatic" }.Concat(wifiProfiles.Select(profile => profile.Name)).ToList());
        var selectedWifiProfile = wifiProfiles.ToList().FindIndex(
            profile => profile.Uuid == preferences.WifiProfile
        );
        wifiProfileInput.SelectedItem = selectedWifiProfile + 1;
        SetFontChoices(preferences.NerdFont);
        ConfigureWindow();
        ColorScheme = CreatePalette();
        ApplyApplicationPalette(ColorScheme);
        (fontSizeInput, themeInput) = CreateDisplayInputs(preferences);
        (keyboardLayouts, keyboardLayoutInput) = CreateKeyboardLayoutInput(preferences);
        hostnameInput = CreateTextInput(preferences.Hostname, 1);
        usernameInput = CreateTextInput(preferences.Username, 13);
        (timezones, timezoneInput) = CreateTimezoneInput(preferences);
        autoLoginInput = new CheckBox("Automatic login", preferences.AutoLogin)
        {
            X = 1,
            Y = 9
        };
        discordInput = CreateApplicationToggle("Discord (Discordo)", preferences.EnableDiscord, 4);
        emailInput = CreateApplicationToggle("Email (aerc)", preferences.EnableEmail, 5);
        readerInput = CreateApplicationToggle("Reader", preferences.EnableReader, 6);
        budgetingInput = CreateApplicationToggle("Budgeting (hledger-textual)", preferences.EnableBudgeting, 7);
        calculatorInput = CreateApplicationToggle("Calculator (Numbat)", preferences.EnableCalculator, 8);
        (tabs, pages) = CreateTabs(section);
        Add(tabs);
        ConfigureNavigation();
    }

    private void ConfigureWindow()
    {
        X = 0;
        Y = 0;
        Width = Dim.Fill();
        Height = Dim.Fill();
    }

    private static (TextField FontSize, RadioGroup Theme) CreateDisplayInputs(Preferences preferences)
    {
        var fontSizeInput = CreateTextInput(preferences.FontSize.ToString(CultureInfo.InvariantCulture), 1);
        fontSizeInput.Width = 8;
        var themeInput = new RadioGroup(new NStack.ustring[] { "Dark", "Light" })
        {
            X = 22,
            Y = 3,
            SelectedItem = preferences.Theme == "light" ? 1 : 0
        };
        return (fontSizeInput, themeInput);
    }

    private static (IReadOnlyList<KeyboardLayout> Layouts, CosmoComboBox Input) CreateKeyboardLayoutInput(
        Preferences preferences
    )
    {
        var keyboardLayouts = KeyboardLayouts.ReadInstalledAndCurrentLayouts();
        var keyboardLayoutInput = new CosmoComboBox
        {
            X = 22,
            Y = 11,
            Width = 52,
            Height = 7
        };
        keyboardLayoutInput.SetSource(keyboardLayouts.Select(layout => layout.Label).ToList());
        keyboardLayoutInput.SelectedItem = keyboardLayouts.ToList().FindIndex(
            layout => layout.Layout == preferences.KeyboardLayout && layout.Variant == preferences.KeyboardVariant
        );
        return (keyboardLayouts, keyboardLayoutInput);
    }

    private static (IReadOnlyList<string> Timezones, CosmoComboBox Input) CreateTimezoneInput(Preferences preferences)
    {
        var timezones = SystemTimezones.ReadInstalled(preferences.Timezone);
        var timezoneInput = new CosmoComboBox
        {
            X = 22,
            Y = 3,
            Width = 52,
            Height = 7
        };
        timezoneInput.SetSource(timezones.ToList());
        timezoneInput.SelectedItem = timezones.ToList().IndexOf(preferences.Timezone);
        return (timezones, timezoneInput);
    }

    private static TabView.Tab CreateTab(string title, View form)
    {
        form.Width = Dim.Fill();
        form.Height = Dim.Fill();
        // TabView flattens one level; retain the form's independent focus order.
        var container = new View
        {
            Width = Dim.Fill(),
            Height = Dim.Fill()
        };
        container.Add(form);
        return new TabView.Tab(title, container);
    }

    private (TabView Tabs, TabView.Tab[] Pages) CreateTabs(string section)
    {
        var pages = new[]
        {
            CreateTab("Welcome", CreateWelcomeView()),
            CreateTab("Display", CreateDisplayView()),
            CreateTab("System", CreateSystemView()),
            CreateTab("Applications", CreateApplicationsView()),
            CreateTab("Font", CreateFontView()),
            CreateTab("Network", CreateNetworkView()),
            CreateTab("Services", CreateServicesView())
        };
        var tabs = new TabView
        {
            X = 0,
            Y = 0,
            Width = Dim.Fill(),
            Height = Dim.Fill(3)
        };
        foreach (var page in pages)
        {
            tabs.AddTab(page, false);
        }
        var selectedTabIndex = section switch
        {
            "display" => 1,
            "system" => 2,
            "applications" => 3,
            "font" => 4,
            "network" => 5,
            "services" => 6,
            _ => 0
        };
        tabs.SelectedTab = pages[selectedTabIndex];
        return (tabs, pages);
    }

    private static ColorScheme CreatePalette()
    {
        var palette = new ColorScheme
        {
            Normal = Application.Driver.MakeAttribute(Color.Gray, Color.Black),
            Focus = Application.Driver.MakeAttribute(Color.White, Color.DarkGray),
            HotNormal = Application.Driver.MakeAttribute(Color.BrightCyan, Color.Black),
            HotFocus = Application.Driver.MakeAttribute(Color.BrightCyan, Color.DarkGray),
            Disabled = Application.Driver.MakeAttribute(Color.DarkGray, Color.Black)
        };
        return palette;
    }

    private static void ApplyApplicationPalette(ColorScheme palette)
    {
        Colors.Base = palette;
        Colors.Dialog = palette;
        Application.Top.ColorScheme = palette;
    }

    private static TextField CreateTextInput(string value, int row, bool secret = false)
    {
        return new TextField(value)
        {
            X = 22,
            Y = row,
            Width = 28,
            Secret = secret
        };
    }

    private static CheckBox CreateApplicationToggle(string label, bool enabled, int row)
    {
        return new CheckBox(label, enabled)
        {
            X = 1,
            Y = row
        };
    }

    private static Label CreateLabel(string text, int row)
    {
        return new Label(text)
        {
            X = 1,
            Y = row
        };
    }

    private static View CreateWelcomeView()
    {
        var view = new View();
        view.Add(
            CreateLabel(
                "Welcome to CosmOS\n\nSet your display, system and application preferences.\n\n"
                + "Save and Apply saves your settings, then applies them after this window closes.",
                1
            )
        );
        return view;
    }

    private View CreateDisplayView()
    {
        var view = new View();
        view.Add(CreateLabel("Font size (8–24):", 1), fontSizeInput);
        view.Add(CreateLabel("Colour scheme:", 3), themeInput);
        return view;
    }

    private View CreateSystemView()
    {
        var view = new View();
        view.Add(CreateLabel("Hostname:", 1), hostnameInput);
        view.Add(CreateLabel("Timezone:", 3), timezoneInput);
        view.Add(CreateLabel("Password (optional):", 5), passwordInput);
        view.Add(CreateLabel("Confirm password:", 7), passwordConfirmationInput);
        view.Add(autoLoginInput);
        view.Add(CreateLabel("Keyboard layout:", 11), keyboardLayoutInput);
        view.Add(CreateLabel("Username:", 13), usernameInput);
        view.Add(CreateLabel("Username changes take effect after reboot.", 15));
        view.Add(CreateLabel("Graphical keyboard changes take effect next session.", 17));
        return view;
    }

    private View CreateApplicationsView()
    {
        var view = new View();
        view.Add(
            CreateLabel(
                "Enabled applications appear under Space → Applications.\n"
                + "Disabling keeps installed software and personal data.",
                1
            )
        );
        view.Add(discordInput, emailInput, readerInput, budgetingInput, calculatorInput, smsInput);
        return view;
    }

    private void SetFontChoices(string selected)
    {
        nerdFontInput.SetSource(fonts.Select(font => font.Asset).ToList());
        nerdFontInput.SelectedItem = Math.Max(0, fonts.ToList().FindIndex(font => font.Asset == selected));
    }

    private View CreateFontView()
    {
        var view = new View();
        var refresh = new Button("Refresh font list") { X = 1, Y = 13 };
        refresh.Clicked += RefreshFonts;
        view.Add(CreateLabel("Nerd Font Mono:", 1), nerdFontInput, refresh);
        view.Add(CreateLabel("Save and Apply downloads the selected font.", 15));
        return view;
    }

    private void RefreshFonts()
    {
        try
        {
            var selected = nerdFontInput.SelectedItem >= 0 ? fonts[nerdFontInput.SelectedItem].Asset : "UbuntuMono";
            fonts = NerdFonts.RefreshCatalog();
            SetFontChoices(selected);
        }
        catch (Exception error)
        {
            MessageBox.ErrorQuery("Fonts", error.Message, "OK");
        }
    }

    private View CreateNetworkView()
    {
        var view = new View();
        view.Add(wifiEnabledInput);
        view.Add(CreateLabel("Saved Wi-Fi:", 3), wifiProfileInput);
        view.Add(CreateLabel("Add networks through System → Wi-Fi (nmtui).", 14));
        return view;
    }

    private View CreateServicesView()
    {
        var view = new View();
        view.Add(CreateLabel("Calibre OPDS URL:", 1), calibreUrlInput);
        view.Add(CreateLabel("Example: http://server:8080/opds", 3));
        return view;
    }

    private static Button CreateButton(string label, int column)
    {
        return new Button(label)
        {
            X = column,
            Y = Pos.AnchorEnd(2)
        };
    }

    private void ConfigureNavigation()
    {
        var back = CreateButton("_Back", 1);
        var next = CreateButton("_Next", 14);
        var saveAndApply = CreateButton("_Save and Apply", 27);
        var cancel = CreateButton("_Cancel", 49);
        back.Clicked += () => MoveTab(-1);
        next.Clicked += () => MoveTab(1);
        saveAndApply.Clicked += SavePreferences;
        cancel.Clicked += () => Application.RequestStop();
        KeyPress += key =>
        {
            if (MoveInputFocus(key.KeyEvent.Key))
            {
                key.Handled = true;
                return;
            }
            if (MostFocused is TextField || keyboardLayoutInput.HasFocus || timezoneInput.HasFocus
                || nerdFontInput.HasFocus || wifiProfileInput.HasFocus)
            {
                return;
            }
            Button? button = key.KeyEvent.Key switch
            {
                (Key)'b' or (Key)'B' => back,
                (Key)'n' or (Key)'N' => next,
                (Key)'s' or (Key)'S' => saveAndApply,
                (Key)'c' or (Key)'C' => cancel,
                _ => null
            };
            if (button is null)
            {
                return;
            }
            key.Handled = true;
            button.OnClicked();
        };
        Add(back, next, saveAndApply, cancel);
    }

    private bool MoveInputFocus(Key key)
    {
        if (key is not (Key.CursorUp or Key.CursorDown))
        {
            return false;
        }
        if (keyboardLayoutInput.IsListOpen || timezoneInput.IsListOpen
            || nerdFontInput.IsListOpen || wifiProfileInput.IsListOpen)
        {
            return false;
        }
        if (MostFocused is RadioGroup)
        {
            return false;
        }
        var form = tabs.SelectedTab.View;
        var focusedAncestor = MostFocused;
        while (focusedAncestor is not null && focusedAncestor != form)
        {
            focusedAncestor = focusedAncestor.SuperView;
        }
        if (focusedAncestor is null)
        {
            return false;
        }
        return key == Key.CursorUp ? form.FocusPrev() : form.FocusNext();
    }

    private void MoveTab(int direction)
    {
        var index = Array.IndexOf(pages, tabs.SelectedTab);
        tabs.SelectedTab = pages[Math.Clamp(index + direction, 0, pages.Length - 1)];
    }

    private Preferences ReadFormPreferences()
    {
        if (!double.TryParse(fontSizeInput.Text.ToString(), CultureInfo.InvariantCulture, out var fontSize))
        {
            throw new Exception("Enter a numeric font size.");
        }
        if (keyboardLayoutInput.SelectedItem < 0)
        {
            throw new Exception("Choose a keyboard layout from the list.");
        }
        if (timezoneInput.SelectedItem < 0)
        {
            throw new Exception("Choose a timezone from the list.");
        }
        var keyboard = keyboardLayouts[keyboardLayoutInput.SelectedItem];
        return new Preferences
        {
            Username = usernameInput.Text.ToString() ?? "",
            NerdFont = fonts[nerdFontInput.SelectedItem].Asset,
            NerdFontVersion = fonts[nerdFontInput.SelectedItem].Version,
            NerdFontChecksum = fonts[nerdFontInput.SelectedItem].Checksum,
            EnableSms = smsInput.Checked,
            CalibreUrl = calibreUrlInput.Text.ToString() ?? "",
            WifiEnabled = wifiEnabledInput.Checked,
            WifiProfile = wifiProfileInput.SelectedItem > 0 ? wifiProfiles[wifiProfileInput.SelectedItem - 1].Uuid : "",
            KeyboardLayout = keyboard.Layout,
            KeyboardVariant = keyboard.Variant,
            AutoLogin = autoLoginInput.Checked,
            FontSize = fontSize,
            Theme = themeInput.SelectedItem == 1 ? "light" : "dark",
            Hostname = hostnameInput.Text.ToString() ?? "",
            Timezone = timezones[timezoneInput.SelectedItem],
            EnableDiscord = discordInput.Checked,
            EnableEmail = emailInput.Checked,
            EnableReader = readerInput.Checked,
            EnableBudgeting = budgetingInput.Checked,
            EnableCalculator = calculatorInput.Checked
        };
    }

    private string ReadConfirmedPassword()
    {
        var password = passwordInput.Text.ToString() ?? "";
        if (password != passwordConfirmationInput.Text.ToString())
        {
            throw new Exception("Passwords do not match.");
        }
        if (password.Length > 0 && password.Length < 8)
        {
            throw new Exception("Set a password of at least 8 characters.");
        }
        if (password.Contains('\n') || password.Contains('\r'))
        {
            throw new Exception("Password must be a single line.");
        }
        return password;
    }

    private void SavePreferences()
    {
        try
        {
            var preferences = ReadFormPreferences();
            var password = ReadConfirmedPassword();
            try
            {
                submit(preferences, password);
            }
            finally
            {
                ClearPasswordInputs();
            }
            Application.RequestStop();
        }
        catch (Exception error)
        {
            MessageBox.ErrorQuery("Setup", error.Message, "OK");
        }
    }

    private void ClearPasswordInputs()
    {
        passwordInput.Text = "";
        passwordConfirmationInput.Text = "";
    }
}
