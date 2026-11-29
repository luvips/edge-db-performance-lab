# Limites del experimento: valores PROVISIONALES para el piloto (propuestos por la IA, 2026-11-28)
Estado: escritos en configs/experiment.json. La estudiante delego la eleccion; falta su ACEPTACION explicita. Se revisan tras el piloto. Intervencion de IA a registrar en _para_revisar/audit/.

| Parametro | Valor | Fundamento |
|---|---|---|
| max_temp_c | 75 | Parada y corrida INVALIDA. Raspberry Pi documenta limite duro de 85 C en todos los modelos y un limite blando de 80 C en la Pi 4 (para la Zero 2 W no encontre un limite blando documentado); 75 C deja 5 C antes del menor umbral documentado. Baseline en reposo: 38.6-42.4 C (ambiente declarado 21 C exterior). Una Pi sin disipador sube rapido y el monitor muestrea cada 5 s, por eso el margen. Vista EdgeScope: --temp-aviso 70 (solo visual). |
| stale_after_s | 10 | Telemetria a ~1 Hz (intervalo medido 1.07 s, max 1.08 s) con RTT Wi-Fi max 44-54 ms: 10 s son unas 9 muestras perdidas, muy por encima de la variacion observada y suficiente para detectar una Pi caida sin esperar toda la corrida. |
| warmup_s | 30 | Estabilizar cache del motor y que el gobernador suba de 600 MHz (reposo) a 1 GHz. NO medido: el piloto debe comparar los primeros 30 s con el resto; si el rendimiento aun cambia, alargar. |
| measure_s | 60 | Con 1 cliente, 60 s deben dar varios miles de operaciones si la latencia es de decenas de ms; condicion de validez a verificar en el piloto: al menos 1000 operaciones validas por corrida para que p95/p99 tengan sentido. NO medido todavia. |
| cooldown_s | 120 | La temperatura debe volver cerca del reposo (~42 C) antes de la siguiente repeticion. NO medido: el piloto debe mostrar si 120 s bastan; si no, alargar. |
| op_timeout_ms | null | Sin definir hasta ver latencias del piloto. |
| abort_on_undervoltage | true | Ya en la config: parada si el bit actual de bajo voltaje se activa. Recordar: la Zero no mide la entrada de 5 V. |

Duracion por repeticion: 30+60+120 = 210 s mas carga, reinicios y verificaciones. Estimacion burda, a revisar tras el piloto.
Fuentes: Raspberry Pi, whitepaper "Use case specific thermal performance of Raspberry Pi SBCs" (limite duro 85 C; Zero 2 W consumo minimo 0.6-1.2 W); documentacion de Raspberry Pi sobre gestion de frecuencia y control termico (85 C en todos los modelos); circle-rpi (Zero 2: maxima 1000 MHz, arranque 600 MHz).
