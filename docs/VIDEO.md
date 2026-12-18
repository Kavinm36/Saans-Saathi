# Saans Saathi demo video

**Target cut** 2:42, including the end card. Record the [live app](https://main.d2oi249xkrdm8y.amplifyapp.com) with the app in a 390 × 844 viewport. Switch to desktop for the AWS console. The narration below is the spoken track. Screen actions are recording cues.

## 0:00–0:20 · Ramesh’s question

**On screen** Open the live homepage. Frame the GRAP stage, the date it took effect, the latest CAQM order date and the AQI reading.

**Say** “Ramesh drives a BS-IV diesel taxi in Noida. Before taking a fare, he needs to know whether he can drive under the rules in force. The AQI tells him how polluted the air is. The CAQM order tells him which GRAP stage applies. Saans Saathi puts both on one screen.”

## 0:20–0:58 · Check the taxi

**On screen** Tap **Check my vehicle**. Show **Taxi**, **Diesel**, **BS-IV** and **Noida (Gautam Budh Nagar)**. Tap **Check vehicle**. Hold on the current verdict. Scroll to the citation and **If GRAP rises**. Point to the Stage III outlook.

**Say** “I’ll enter Ramesh’s vehicle details. With Stage II in force, the checker says this taxi is allowed under the GRAP rules it evaluates. Here’s the official clause and the page it comes from. The outlook shows that this verdict changes if Stage III is invoked. A deterministic rules engine decides the vehicle verdict.”

## 0:58–1:36 · Ask in Hindi and open the citation

**On screen** Tap **Ask**, switch to Hindi and enter **ग्रैप स्टेज 2 में आम लोगों को क्या करना चाहिए?** Hold on the Hindi answer. Show the citation with the order number, date and page. Open it and show the Stage II Citizens’ Charter in the PDF.

**Say** “Now I’ll ask in Hindi what residents should do under Stage II. The answer explains the guidance in Hindi, including using public transport. I can open the citation and read the official Citizens’ Charter on the cited page.”

## 1:36–2:15 · Show AWS handling the request

**On screen** Switch to the desktop recording. Show the live app served by **AWS Amplify Hosting**. In the browser’s Network panel, select the Hindi **POST /ask** request and show its **200** status. Switch to **CloudWatch → Logs → Log groups** in **Asia Pacific (Sydney), ap-southeast-2**. Open the Ask Lambda’s latest log stream and show the invocation at the time of the demo request. Keep the network preview and log view cropped to the endpoint, status and timing.

**Say** “Amplify Hosting serves the app. This Hindi question just went through API Gateway to Lambda. Here’s the request in the browser and the Lambda invocation in CloudWatch. The backend uses Amazon Bedrock to retrieve and explain passages from the CAQM corpus. The citation opens the original PDF stored in S3.”

## 2:15–2:42 · Measured results and close

**On screen** Show both eval reports or a single slide with **34–36/40 across two live runs**, **40 human-verified English and Hindi questions** and **p95 ≈ 3.1 seconds**. End on the live app URL and **Gururaghav K K · Kavin**.

**Say** “On forty human-verified questions in English and Hindi, two live runs scored thirty-four and thirty-six out of forty. Ninety-five percent of requests completed in about three point one seconds. Saans Saathi gives Delhi-NCR residents a verdict they can check against the order.”

## Recording notes

- Confirm the banner stage and taxi verdict just before recording. If the stage has changed, read the actual verdict and show any available higher-stage outlook.
- The rehearsed Hindi prompt retrieved Direction No. 104, page 21. If it declines during recording, use **स्टेज 3 में किन कक्षाओं के लिए हाइब्रिड पढ़ाई होती है?** and say “This explains which classes move to hybrid learning if Stage III is invoked.” Open the citation the app returns.
- Pre-open the AWS console and identify the Ask Lambda’s log group. Match the CloudWatch invocation to the demo request by time. Crop credentials, account details and signed PDF URL query strings out of the recording.
- Cut load and tab-switch pauses as needed. Hold long enough for viewers to read the verdict, Hindi citation and score. Check the export stays below 3:00 and plays while signed out after upload.

**Score evidence** [34/40 run, p95 3.14 s](../eval/results_20261218_173810.md) · [36/40 run, p95 3.15 s](../eval/results_20261218_173932.md)
