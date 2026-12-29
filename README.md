# CANchovy

**CANchovy is a galvanically isolated USB-C to CAN adapter with two RJ45 sockets and a configurable pinout.**

Plug it inline on an existing CAN bus to capture traffic on your laptop. All eight pins pass straight through between the sockets. You can also send frames, or flip the **SILENT** switch to prevent transmission in hardware.

![Two CANchovy adapters on a lab bench, one with the PCB exposed and one with the printed lid fitted](Images/desk.png)

Different equipment uses different RJ45 pinouts. Solder jumpers let you match the board to your cable’s pinout. The sockets are for CAN, not Ethernet.

Based on the MKS CANable 2.0, CANchovy supports Classical CAN and CAN FD with the right [firmware](#firmware).

[Pinout](#setting-the-rj45-pinout) · [Switches](#switch-settings) · [Firmware](#firmware) · [Order a board](#ordering-a-board) · [Print the case](#enclosure)

## Setting the RJ45 pinout

Check your equipment’s RJ45 pinout and disconnect all cables. On the underside of the board, bridge **one solder jumper in each bank** (`CAN_H`, `CAN_L` and `0V`) to match the corresponding RJ45 pin.

For reliable operation, connect `0V` to the CAN bus ground. This gives the transceiver a common reference while maintaining galvanic isolation between the CAN bus and USB.

**Check the numbers in each bank.** The `0V` bank is numbered in the opposite direction to `CAN_H` and `CAN_L`.

![Underside jumper banks for 0V, CAN_H and CAN_L, each with eight numbered positions](Images/jumpers.png)

> [!WARNING]
> Use a different pin for each signal. Bridging two signals to the same pin shorts them together.
>
> **Rev B boards have the pin numbers printed backwards.** Check the [Rev B errata](https://github.com/fred314159265/CANchovy/releases/tag/RELEASE_REV_B) before soldering.

## Switch settings

**TERM** is the switch nearest USB-C. **SILENT** is the one nearest the RJ45 sockets.

| Switch | On | Off |
| --- | --- | --- |
| **TERM** | Adds 120 Ω across CAN_H and CAN_L | Leaves termination to the rest of the bus |
| **SILENT** | Listen only | Send and receive |

For passive monitoring in the middle of a bus, set **TERM off** and **SILENT on**. Only enable TERM if CANchovy is at an end that needs termination.

## Firmware

The [v1.0 release](https://github.com/fred314159265/CANchovy/releases/tag/RELEASE_REV_1.0) includes two firmware builds. Choose the one your software expects.

| If you use… | Flash this build |
| --- | --- |
| Linux SocketCAN or [python-can with gs_usb](https://python-can.readthedocs.io/en/stable/interfaces/gs_usb.html) | **budgetcan** (`gs_usb`), tested with CAN FD |
| Software that expects a serial port | **SLCAN**. For CAN FD, your application must support the CANable FD extension. |

Remove the lid to reach **BOOT**. Hold it down while plugging in USB-C to enter the bootloader. Use [WebDFU](https://devanlai.github.io/webdfu/dfu-util/) to flash a downloaded binary. The [CANable 2.0 web updater](https://canable.io/updater/canable2.html) also offers SLCAN and candleLight builds.

<details>
<summary>CAN FD support and firmware versions</summary>

- The tested budgetcan build uses the `board_canablev2` target at commit `e8fb8efebdac22019dc7e73dfec773c6fd2ec5a8`. For CAN FD with the Linux `gs_usb` driver, use a kernel newer than 5.18.
- CAN FD hasn't been verified on CANchovy with the updater's candleLight build.
- You can [attach an SLCAN serial port to SocketCAN](https://elinux.org/Bringing_CAN_interface_up) for Classical CAN. For CAN FD on SocketCAN, use the budgetcan build above. See the [CANable SLCAN firmware](https://github.com/normaldotcom/canable2-fw) for the serial protocol.

</details>

## Ordering a board

CANchovy v1.0 uses the same circuit as the tested Rev A and B boards. I’ve triple-checked the corrected RJ45 jumper labels against the pin mapping, though I haven’t built a v1.0 board yet.

Download [the v1.0 manufacturing pack](https://github.com/fred314159265/CANchovy/releases/download/RELEASE_REV_1.0/CANchovy_1.0_2024-04-18.zip) and unzip it. For JLCPCB, upload the inner `CANchovy_1.0.zip` for fabrication, then use `bom.csv` and `positions.csv` for assembly. The recommended four-layer controlled-impedance stack-up is `JLC04161H-7628`.

[PDF schematic](https://github.com/fred314159265/CANchovy/releases/download/RELEASE_REV_1.0/CANchovy_PCB_v1.0.pdf) · [KiCad project](CANchovy_PCB/) · [All releases](https://github.com/fred314159265/CANchovy/releases)

<details>
<summary>Build cost and revision history</summary>

The board uses JLCPCB basic parts where possible. A batch of five assembled boards cost about US$20 each including postage. Check current pricing and component availability before ordering.

- **v1.0** updates the D2 and D3 part numbers for availability and moves the design to KiCad 8.
- **Rev C** corrects the silkscreen and adds teardrops and thermal relief on the 0V jumpers.
- **Revs A and B** had errors in the silkscreen.

</details>

## Enclosure

- **With the lid fitted**, use two M4 × 8 mm socket head cap screws in the recessed holes beside the USB-C connector.
- **With the lid off**, use shorter M4 screws or fit a **3D-printed spacer washer** under each 8 mm screw head. Without spacers, the 8 mm screws can punch through the base.

For each washer, try **3.4 mm thick × 8 mm outer diameter** with a **4.5 mm hole**. This replaces the height of the lid under the screw head.

[Base STEP](MCAD/CANchovy_Case-PartsCase_Base.step) · [Lid STEP](MCAD/CANchovy_Case-PartsCase_Top.step) · [FreeCAD source](MCAD/CANchovy_Case.FCStd)

<p align="center">
<img src="Images/assembly.png" width="420" alt="Exploded view showing the printed lid, populated board and base in assembly order">
</p>
