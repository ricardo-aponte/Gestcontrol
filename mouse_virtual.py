import cv2
import mediapipe as mp
import pyautogui
import math
import numpy as np



from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

#config
anchocam, altocam = 1280, 720
cuadro = 150
suavizado = 4
distancia_click = 60

p_loc_x, p_loc_y = 0, 0
c_loc_x, c_loc_y = 0, 0
click_izq_activado = False
click_der_activado = False
doble_click_activado = False

cap = cv2.VideoCapture(0)
cap.set(3, anchocam)
cap.set(4, altocam)

detector = mp.solutions.hands.Hands(max_num_hands=2, min_detection_confidence=0.7)
dibujo = mp.solutions.drawing_utils
ancho_pantalla, alto_pantalla = pyautogui.size()

# --- AUDIO ---
try:
    devices = AudioUtilities.GetSpeakers()
    try:
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        volumen = cast(interface, POINTER(IAudioEndpointVolume))
    except AttributeError:
        volumen = devices.EndpointVolume
    rango_volumen = volumen.GetVolumeRange()
    min_vol, max_vol = rango_volumen[0], rango_volumen[1]
    audio_disponible = True
except:
    audio_disponible = False


def detectar_dedos_arriba(lista_puntos):
    """Devuelve una lista de 5 valores (1/0) indicando si cada dedo está arriba.
    Orden: Pulgar, Índice, Medio, Anular, Meñique.
    """
    dedos = []
    # Pulgar
    if lista_puntos[4][0] > lista_puntos[3][0]:
        dedos.append(1)
    else:
        dedos.append(0)
    # Otros 4 dedos
    for tip in [8, 12, 16, 20]:
        if lista_puntos[tip][1] < lista_puntos[tip - 2][1]:
            dedos.append(1)
        else:
            dedos.append(0)
    return dedos

print("\n--- MOUSE FINAL CON DOBLE CLICK ---")
print("MOVER: Solo Índice")
print("CLICK IZQ: Modo Paz (Índice+Medio) -> Juntar")
print("DOBLE CLICK: Pulgar + Anular")
print("CLICK DER: Pulgar + Meñique")

nombre_ventana = "Proyecto Final - Completo"
cv2.namedWindow(nombre_ventana, cv2.WINDOW_NORMAL)
cv2.setWindowProperty(nombre_ventana, cv2.WND_PROP_TOPMOST, 1)
cv2.resizeWindow(nombre_ventana, 1000, 700)

while True:
    ret, frame = cap.read()
    if not ret: break
    frame = cv2.flip(frame, 1)
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    resultados = detector.process(frame_rgb)

    if resultados.multi_hand_landmarks:
        for hand_landmarks, handedness in zip(resultados.multi_hand_landmarks, resultados.multi_handedness):
            dibujo.draw_landmarks(frame, hand_landmarks, mp.solutions.hands.HAND_CONNECTIONS)
            etiqueta_mano = handedness.classification[0].label

            lp = []
            for lm in hand_landmarks.landmark:
                h, w, c = frame.shape
                lp.append([int(lm.x * w), int(lm.y * h)])

            # MANO DERECHA (control del mouse)
            if etiqueta_mano == "Right":
                x4, y4 = lp[4]
                x8, y8 = lp[8]
                x12, y12 = lp[12]
                x16, y16 = lp[16]
                x20, y20 = lp[20]

                indice_arriba = y8 < lp[6][1]
                medio_arriba = y12 < lp[10][1]

                # 1. MOVER MOUSE (solo índice arriba)
                if indice_arriba and not medio_arriba:
                    cv2.rectangle(frame, (cuadro, cuadro), (anchocam - cuadro, altocam - cuadro), (255, 0, 255), 2)
                    x3 = np.interp(x8, (cuadro, anchocam - cuadro), (0, ancho_pantalla))
                    y3 = np.interp(y8, (cuadro, altocam - cuadro), (0, alto_pantalla))

                    c_loc_x = p_loc_x + (x3 - p_loc_x) / suavizado
                    c_loc_y = p_loc_y + (y3 - p_loc_y) / suavizado

                    try:
                        pyautogui.moveTo(c_loc_x, c_loc_y)
                    except:
                        pass
                    p_loc_x, p_loc_y = c_loc_x, c_loc_y

                    cv2.circle(frame, (x8, y8), 10, (255, 255, 0), cv2.FILLED)

                # 2. CLICK IZQUIERDO (índice + medio)
                elif indice_arriba and medio_arriba:
                    dist_izq = math.hypot(x8 - x12, y8 - y12)
                    cv2.line(frame, (x8, y8), (x12, y12), (0, 255, 0), 2)

                    if dist_izq < distancia_click:
                        cv2.circle(frame, (x12, y12), 15, (0, 255, 0), cv2.FILLED)
                        if not click_izq_activado:
                            pyautogui.click()
                            click_izq_activado = True
                            print("Click Izquierdo")
                    else:
                        click_izq_activado = False

                # 3. DOBLE CLICK (anular + pulgar)
                dist_doble = math.hypot(x16 - x4, y16 - y4)
                if dist_doble < 65:
                    cv2.circle(frame, (x16, y16), 15, (255, 0, 0), cv2.FILLED)
                    if not doble_click_activado:
                        pyautogui.doubleClick()
                        doble_click_activado = True
                        print("Doble Click!")
                else:
                    doble_click_activado = False

                # 4. CLICK DERECHO (meñique + pulgar)
                dist_der = math.hypot(x20 - x4, y20 - y4)
                if dist_der < 65:
                    cv2.circle(frame, (x20, y20), 15, (0, 0, 255), cv2.FILLED)
                    if not click_der_activado:
                        pyautogui.rightClick()
                        click_der_activado = True
                        print("Click Derecho")
                else:
                    click_der_activado = False

            # MANO IZQUIERDA (volumen y scroll)
            if etiqueta_mano == "Left":
                x4, y4 = lp[4]
                x8, y8 = lp[8]
                dedos = detectar_dedos_arriba(lp)

                if audio_disponible and dedos.count(1) < 5:
                    longitud = math.hypot(x8 - x4, y8 - y4)
                    cv2.line(frame, (x4, y4), (x8, y8), (255, 0, 0), 3)
                    vol = np.interp(longitud, [50, 250], [min_vol, max_vol])
                    volumen.SetMasterVolumeLevel(vol, None)
                    cv2.putText(frame, "VOLUMEN", (50, 80), cv2.FONT_HERSHEY_PLAIN, 3, (255, 0, 0), 3)

                elif dedos.count(1) == 5:
                    cv2.putText(frame, "SCROLL", (50, 80), cv2.FONT_HERSHEY_PLAIN, 3, (0, 255, 255), 3)
                    mapa_scroll = np.interp(y8, (100, altocam - 100), (20, -20))
                    if abs(mapa_scroll) > 5:
                        pyautogui.scroll(int(mapa_scroll * 2))

    cv2.imshow(nombre_ventana, frame)
    if cv2.waitKey(1) == 27: break

cap.release()
cv2.destroyAllWindows()