var esp = require("espruino");

/** Initialise EspruinoTools and call the callback.
 When the callback is called, the global variable 'Espruino'
 will then contain everything that's needed to use EspruinoTools */
esp.init(function() {
  Espruino.Config.BAUD_RATE = "115200";
  esp.sendCode("CE:B4:F7:C7:3A:F6", "Bangle.buzz()\n", function() {
    console.log('Done!');
  });
});
