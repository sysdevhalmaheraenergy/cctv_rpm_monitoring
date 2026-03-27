import cv2
import argparse

def click_event(event, x, y, flags, params):
    if event == cv2.EVENT_LBUTTONDOWN:
        print(f"{x},{y}", end=" ")
        points.append((x, y))
        cv2.circle(img, (x, y), 5, (0, 0, 255), -1)
        cv2.imshow('image', img)
        if len(points) == 4:
            print("\nCopy the points above and use them in --calib-points")
            print("Press any key to exit.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=str, required=True, help="Path to video or image")
    args = parser.parse_args()

    cap = cv2.VideoCapture(args.source)
    ret, img = cap.read()
    if not ret:
        print("Error: Could not read source")
        exit()

    points = []
    print("Click 4 points on the ground that form a rectangle in the real world.")
    print("Order: Top-Left, Top-Right, Bottom-Right, Bottom-Left")
    
    cv2.imshow('image', img)
    cv2.setMouseCallback('image', click_event)
    cv2.waitKey(0)
    cv2.destroyAllWindows()
