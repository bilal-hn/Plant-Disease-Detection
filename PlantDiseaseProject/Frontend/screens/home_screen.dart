import 'dart:convert';
import 'dart:typed_data';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:http/http.dart' as http;
import 'result_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  final ImagePicker _picker = ImagePicker();
  bool _isLoading = false;

  // ⚠️ WEB TIP: Use '127.0.0.1' for same PC, or your LAN IP (192.168.x.x)
  final String apiUrl = "http://127.0.0.1:5000/predict";

  Future<void> _pickImage() async {
    final XFile? photo = await _picker.pickImage(source: ImageSource.gallery);

    if (photo != null) {
      final bytes = await photo.readAsBytes();
      _uploadImage(bytes, photo.name);
    }
  }

  Future<void> _uploadImage(Uint8List imageBytes, String filename) async {
    setState(() => _isLoading = true);

    try {
      var request = http.MultipartRequest('POST', Uri.parse(apiUrl));
      request.files.add(
        http.MultipartFile.fromBytes('file', imageBytes, filename: filename),
      );

      var response = await request.send();
      var responseData = await response.stream.bytesToString();
      var jsonResponse = json.decode(responseData);

      if (response.statusCode == 200 && jsonResponse['status'] == 'success') {
        String diagnosis = jsonResponse['diagnosis'];
        String confidence = "Confidence: ${jsonResponse['confidence']}";
        Color statusColor = diagnosis.toLowerCase().contains("healthy") 
            ? Colors.green 
            : Colors.red;

        if (!mounted) return;

        // Navigate to Result Page and pass the data
        Navigator.push(
          context,
          MaterialPageRoute(
            builder: (context) => ResultScreen(
              imageBytes: imageBytes,
              diagnosis: diagnosis,
              confidence: confidence,
              statusColor: statusColor,
            ),
          ),
        );
      } else {
        _showError("Server Error or Image Rejected");
      }
    } catch (e) {
      _showError("Connection Failed: $e");
    } finally {
      setState(() => _isLoading = false);
    }
  }

  void _showError(String message) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(message), backgroundColor: Colors.red),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text("Upload Leaf")),
      body: Center(
        child: _isLoading
            ? const Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  CircularProgressIndicator(),
                  SizedBox(height: 20),
                  Text("Analyzing Leaf..."),
                ],
              )
            : Column(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Icon(Icons.cloud_upload_outlined, size: 100, color: Colors.grey[400]),
                  const SizedBox(height: 20),
                  const Text(
                    "Upload a photo to detect disease",
                    style: TextStyle(fontSize: 18, color: Colors.grey),
                  ),
                  const SizedBox(height: 40),
                  ElevatedButton.icon(
                    onPressed: _pickImage,
                    icon: const Icon(Icons.add_photo_alternate),
                    label: const Text("Select from Gallery"),
                    style: ElevatedButton.styleFrom(
                      padding: const EdgeInsets.symmetric(horizontal: 40, vertical: 20),
                      textStyle: const TextStyle(fontSize: 18),
                      backgroundColor: Colors.green,
                      foregroundColor: Colors.white,
                    ),
                  ),
                ],
              ),
      ),
    );
  }
}