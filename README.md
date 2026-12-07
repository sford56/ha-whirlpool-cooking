# Whirlpool Cooking Sensors

Read-only Home Assistant sensors for Whirlpool, KitchenAid and Maytag ranges and wall ovens that use the newer cloud connection, which the built-in Whirlpool integration connects to but does not yet create entities for.

It reuses the built-in Whirlpool integration's connection: no extra login, no second cloud connection, and it never sends anything to the appliance.

## Requirements
- Home Assistant 2026.12 or newer with the built-in Whirlpool integration set up and working.

## Entities
Oven state, cook status, cook mode, oven temperature, set temperature, cook timer (state, length, end time), oven door, oven light, door lock, cooktop in use and warming zone. Probe, delay timer and a few diagnostics are added disabled.

## Setup
Install through the Marketplace as a custom repository, restart, then add "Whirlpool Cooking Sensors" under Settings > Devices & services.

## Notes
Field meanings were checked against a KitchenAid KSGS330 gas range. Other models may report values differently; the integration's diagnostics download includes the raw state and capability file to help map them.
