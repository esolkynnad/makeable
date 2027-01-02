Dein Handventilator ist fertig konstruiert, aber noch nicht gedruckt oder ausprobiert. Bei gemütlichen 100 Kurbelumdrehungen pro Minute brauchst du laut Rechnung am Knauf nur etwa 1,5 bis 2 N, das entspricht 150 bis 200 g.

**So funktioniert er**
- Du hältst den Griff in einer Hand und drehst mit der anderen die Kurbel auf der Rückseite. Der Wind bläst nach vorn zu dir.
- Dreh in Pfeilrichtung, von hinten gesehen im Uhrzeigersinn. Andersherum bläst er schwächer nach hinten.
- Eine Kurbelumdrehung ergibt 13 Umdrehungen des Rotors (148 mm Durchmesser). Bei 100 Kurbelumdrehungen sind das rund 1300 U/min.
- Ich rechne mit etwa 2,5 bis 3,5 m/s Wind, also einer deutlichen Brise. Das ist geschätzt: Die Rechnung ohne Gitter und Getriebekasten ergibt höchstens 4,7 m/s.

**Warum er leicht geht**
- Alle drei Wellen laufen in Kugellagern, die schnelle in besonders kleinen.
- Die Kurbel ist mit 45 mm Radius lang, und der Knauf dreht frei mit.
- Langsamer kurbeln hilft stark: Bei 80 statt 100 Umdrehungen sinkt die Kraft um gut ein Drittel.

**Einkaufen**

| Anzahl | Teil |
|---|---|
| 4 | Kugellager 623ZZ (3×10×4) |
| 2 | Kugellager 6800ZZ (10×19×5) |
| 1 | Zylinderstift 3 h8 × 24 (ISO 2338, nicht m6, der klemmt im Lager) |
| 1 | Sechskantschraube M3×45, Vollgewinde, mit Stoppmutter M3 |
| 1 | Sechskantschraube M4×30, Vollgewinde, mit Stoppmutter M4 |
| 1 | Zylinderschraube M4×40 mit Stoppmutter M4 und großer Scheibe M4 (12 mm außen) |
| 4 | Senkschraube M3×35 |
| 4 | Zylinderschraube M3×12 |
| 2 | Zylinderschraube M3×20 |
| etwas | Silikon- oder PTFE-Fett |

**Drucken (PETG, 0,4-mm-Düse, 0,2 mm Schichthöhe)**

Die STEP-Dateien liegen in Einbaulage, du musst die Teile im Slicer also drehen. Stützen braucht nur der Rotor.

| Teil | Auf das Druckbett | Einstellung |
|---|---|---|
| Rahmen | flache Rückseite, Griff diagonal | 4 Wände, 20 % Füllung |
| Griff hinten | flache Seite | 3 Wände, 15 % |
| Haube | Rückseite (mit den Senkungen) | 4 Wände, 25 % |
| Zwischenrad | großes Rad | 4 Wände, 40 % |
| Kurbelrad | Scheibe, Welle nach oben | 5 Wände, 100 % |
| Lüfterritzel | Seite mit der Sechskanttasche | 100 % |
| Kurbelarm | flache Seite, Zapfen nach oben | 5 Wände, 40 % |
| Knauf | geschlosseneres Ende, weite Öffnung nach oben | 3 Wände, 15 % |
| Rotor | Vorderseite (weite Nabenöffnung) | 3 Wände, 15 %, **mit Stützen** |
| Schutzgitter, 2 Hülsen | flach bzw. stehend | 100 % |

- Für die Rotorstützen kannst du PLA als Trennschicht aus der zweiten Düse nehmen, es löst sich von PETG meist sauber.
- Druck zuerst die Haube und das Kurbelrad und probiere die großen Lager. Sie sollen sich von Hand eindrücken lassen und danach frei drehen. Ist der Sitz zu stramm, erhöhe `LAGER_LUFT` oben in `design.py` auf 0,10 bis 0,15.

**Zusammenbauen**
1. **Lüfterwelle:** Drück je ein 623ZZ von hinten und von vorn in die Lagernase des Rahmens, die lange dünne Hülse dazwischen. Steck die M3×45 von hinten durch Ritzel, Lager und Hülse. Setz vorn den Rotor auf und zieh die Stoppmutter handfest an.
2. **Zwischenrad:** Schieb den Stift ins Zwischenrad und je ein 623ZZ auf beide Enden. Setz es mit dem großen Rad voran in den Rahmen und fette die Zähne dünn.
3. **Knauf:** Leg eine M4-Stoppmutter in die Tasche am Kurbelarm. Steck den Knauf auf den Zapfen und verschraub ihn mit Scheibe und M4×40.
4. **Kurbel:** Drück die beiden 6800ZZ von innen und außen in die Haube, die kurze Hülse dazwischen. Steck die M4×30 von vorn ins Kurbelrad, schieb die Welle durch die Lager, setz den Arm auf und zieh die Stoppmutter an.
5. **Schließen:** Setz die Haube auf den Rahmen und dreh die Kurbel leicht, bis die Zähne greifen. Nimm dafür die vier M3×35. Die M3×20 halten den Griff, die M3×12 das Schutzgitter.

Die M3-Schrauben schneiden ihr Gewinde selbst ins PETG, also nur handfest anziehen. Läuft etwas schwer, dreh Rotor und Kurbel einzeln, bevor du die Haube schließt. So findest du die Ursache schnell.

**Was ich geprüft habe**
- Am Modell überschneiden sich nur die Schraubengewinde mit ihren Löchern, so wie gewollt.
- Die Zahnräder laufen über eine ganze Zahnteilung ohne Klemmen, mit etwa 0,2 mm Spiel.
- Der Rotor hat rundum 2 mm Abstand zum Korb. Kraft und Wind sind berechnet, nicht gemessen.

**Sicherheit:** Die Gitterspalte sind knapp 8 mm breit. Erwachsene Finger bleiben draußen, Kinderfinger und lange Haare nicht unbedingt. Dreh ihn nur mit montiertem Schutzgitter.

**Angenommen habe ich:** Kugellager und Schrauben zum Zukaufen sind in Ordnung, und du hältst ihn etwa 30 cm vor dich. Er passt für Rechts- und Linkshänder.
