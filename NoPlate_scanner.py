import cv2
import pytesseract
import numpy as np
import imutils

# Set the Tesseract-OCR executable path
pytesseract.pytesseract.tesseract_cmd = r'C:\\Program Files\\Tesseract-OCR\\tesseract.exe'

def Scanner():
    print("Initializing webcam...")
    webcam = cv2.VideoCapture(0, cv2.CAP_DSHOW)

    if not webcam.isOpened():
        print("Error: Could not open webcam.")
        return "Camera Error"

    print("Press 's' to take a screenshot or 'q' to quit.")
    
    while True:
        try:
            check, frame = webcam.read()
            if not check:
                print("Error: Could not read frame.")
                continue  # Skip this loop iteration if no frame is captured
            
            cv2.imshow("Capturing", frame)
            key = cv2.waitKey(1)

            if key == ord('s'):
                print("Screenshot key pressed. Capturing image...")
                
                img = frame
                webcam.release()
                print("Image captured. Processing...")

                img = cv2.resize(img, (600, 400))
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                gray = cv2.bilateralFilter(gray, 13, 15, 15)

                edged = cv2.Canny(gray, 30, 200)
                cv2.imshow("Edges", edged)  # Show edges for debugging

                contours = cv2.findContours(edged.copy(), cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
                contours = imutils.grab_contours(contours)
                contours = sorted(contours, key=cv2.contourArea, reverse=True)[:10]

                screenCnt = None
                for c in contours:
                    peri = cv2.arcLength(c, True)
                    approx = cv2.approxPolyDP(c, 0.018 * peri, True)
                    if len(approx) == 4:
                        screenCnt = approx
                        break

                if screenCnt is None:
                    print("No contour detected")
                    return "Number Not Detected"
                else:
                    print("Contour detected. Extracting region of interest...")
                    cv2.drawContours(img, [screenCnt], -1, (0, 0, 255), 3)

                mask = np.zeros(gray.shape, np.uint8)
                new_image = cv2.drawContours(mask, [screenCnt], 0, 255, -1)
                new_image = cv2.bitwise_and(img, img, mask=mask)

                (x, y) = np.where(mask == 255)
                (topx, topy) = (np.min(x), np.min(y))
                (bottomx, bottomy) = (np.max(x), np.max(y))
                Cropped = gray[topx:bottomx + 1, topy:bottomy + 1]

                print("Performing OCR...")
                text = pytesseract.image_to_string(Cropped, config='--psm 11')
                text = text.replace(" ", "")

                img = cv2.resize(img, (500, 300))
                Cropped = cv2.resize(Cropped, (400, 200))

                cv2.imshow('Detected Region', Cropped)
                cv2.imshow('Processed Image', img)

                cv2.waitKey(2000)  # Show results for 2 seconds
                cv2.destroyAllWindows()

                print(f"Detected Text: {text}")
                return text

            elif key == ord('q'):
                print("Quitting program...")
                webcam.release()
                cv2.destroyAllWindows()
                break

        except KeyboardInterrupt:
            print("Keyboard interrupt detected. Closing camera...")
            webcam.release()
            cv2.destroyAllWindows()
            break
