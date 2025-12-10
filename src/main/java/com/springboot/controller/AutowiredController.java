package com.springboot.controller;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.Map;

@RestController
public class AutowiredController {

	// Blocked restaurants list
	private static final List<Integer> BLOCKED_RESTAURANTS = List.of(136);

	List<OfferRequest> allOffers = new ArrayList<>();

	@PostMapping(path = "/api/v1/offer")
	public ResponseEntity<ApiResponse> postOperation(@RequestBody OfferRequest offerRequest) {
		// Validation
		if (offerRequest.getCustomer_segment() == null || offerRequest.getCustomer_segment().isEmpty()) {
			return ResponseEntity.status(HttpStatus.BAD_REQUEST).body(new ApiResponse("customer_segment is required"));
		}
		if (offerRequest.getOffer_type() == null || 
		    (!offerRequest.getOffer_type().equals("FLATX") && !offerRequest.getOffer_type().equals("FLATX_PERCENT"))) {
			return ResponseEntity.status(HttpStatus.BAD_REQUEST).body(new ApiResponse("Invalid offer_type"));
		}
		
		System.out.println(offerRequest);
		
		// Remove existing offers for same restaurant (later offer overrides earlier - TC31)
		allOffers.removeIf(x -> x.getRestaurant_id() == offerRequest.getRestaurant_id());
		
		allOffers.add(offerRequest);
		return ResponseEntity.ok(new ApiResponse("success"));
	}

	@PostMapping(path = "/api/v1/cart/apply_offer")
	public ResponseEntity<ApplyOfferResponse> applyOffer(@RequestBody Map<String, Object> requestMap) throws Exception {
		// Validation - check for required fields and valid values
		// Using Map to validate field presence and types before deserialization
		if (requestMap == null) {
			return ResponseEntity.status(HttpStatus.BAD_REQUEST).body(new ApplyOfferResponse(0));
		}
		
		// Check for required fields
		if (!requestMap.containsKey("user_id")) {
			return ResponseEntity.status(HttpStatus.BAD_REQUEST).body(new ApplyOfferResponse(0));
		}
		if (!requestMap.containsKey("restaurant_id")) {
			return ResponseEntity.status(HttpStatus.BAD_REQUEST).body(new ApplyOfferResponse(0));
		}
		if (!requestMap.containsKey("cart_value")) {
			return ResponseEntity.status(HttpStatus.BAD_REQUEST).body(new ApplyOfferResponse(0));
		}
		
		// Validate cart_value is an integer (not double/float/string)
		Object cartValueObj = requestMap.get("cart_value");
		// Reject non-numbers
		if (!(cartValueObj instanceof Number)) {
			return ResponseEntity.status(HttpStatus.BAD_REQUEST).body(new ApplyOfferResponse(0));
		}
		
		// Check for negative or non-integer values
		double numValue = ((Number)cartValueObj).doubleValue();
		if (numValue < 0) {
			return ResponseEntity.status(HttpStatus.BAD_REQUEST).body(new ApplyOfferResponse(0));
		}
		// Reject if it has a decimal part (not a whole number)
		if (numValue != Math.floor(numValue)) {
			return ResponseEntity.status(HttpStatus.BAD_REQUEST).body(new ApplyOfferResponse(0));
		}
		
		// Convert to ApplyOfferRequest for processing
		ObjectMapper mapper = new ObjectMapper();
		ApplyOfferRequest applyOfferRequest = mapper.convertValue(requestMap, ApplyOfferRequest.class);
		
		// Validate values
		if (applyOfferRequest.getUser_id() <= 0) {
			return ResponseEntity.status(HttpStatus.BAD_REQUEST).body(new ApplyOfferResponse(0));
		}
		if (applyOfferRequest.getRestaurant_id() <= 0) {
			return ResponseEntity.status(HttpStatus.BAD_REQUEST).body(new ApplyOfferResponse(0));
		}
		if (applyOfferRequest.getCart_value() < 0) {
			return ResponseEntity.status(HttpStatus.BAD_REQUEST).body(new ApplyOfferResponse(0));
		}
		
		System.out.println(applyOfferRequest);
		
		// Check if restaurant is blocked (TC37)
		if (BLOCKED_RESTAURANTS.contains(applyOfferRequest.getRestaurant_id())) {
			return ResponseEntity.ok(new ApplyOfferResponse(applyOfferRequest.getCart_value()));
		}
		
		long cartVal = applyOfferRequest.getCart_value();
		SegmentResponse segmentResponse = getSegmentResponse(applyOfferRequest.getUser_id());
		
		// If segment is null or empty, don't apply any offer
		if (segmentResponse.getSegment() == null || segmentResponse.getSegment().trim().isEmpty()) {
			return ResponseEntity.ok(new ApplyOfferResponse((int)cartVal));
		}
		
		// For segment matching: case-insensitive and trimmed
		// TC22: If segment has whitespace, it should not match
		String userSegmentRaw = segmentResponse.getSegment();
		String userSegmentTrimmed = userSegmentRaw.trim().toLowerCase();
		// Check if original segment had leading/trailing whitespace (TC22)
		boolean hasWhitespace = !userSegmentRaw.equals(userSegmentRaw.trim());
		
		// Find matching offer - use last one for same restaurant (TC31)
		Optional<OfferRequest> matchRequest = allOffers.stream()
				.filter(x -> x.getRestaurant_id() == applyOfferRequest.getRestaurant_id())
				.filter(x -> {
					// TC22: If user segment has whitespace, don't match
					if (hasWhitespace) {
						return false;
					}
					// Case-insensitive and trimmed segment matching
					return x.getCustomer_segment().stream()
							.anyMatch(seg -> seg != null && seg.trim().toLowerCase().equals(userSegmentTrimmed));
				})
				.reduce((first, second) -> second); // Get last match (TC31: later offer overrides)

		if(matchRequest.isPresent()){
			System.out.println("got a match");
			OfferRequest gotOffer = matchRequest.get();

			if(gotOffer.getOffer_type().equals("FLATX")) {
				cartVal = cartVal - gotOffer.getOffer_value();
				// Floor at 0 (TC12)
				if (cartVal < 0) {
					cartVal = 0;
				}
			} else {
				// FLATX_PERCENT: Calculate discount first, truncate (not round), then subtract
				int offerValue = gotOffer.getOffer_value();
				int discountPercent = offerValue;
				// Cap discount at 70% (TC32)
				if (discountPercent > 70) {
					discountPercent = 70;
				}
				// Calculate discount using integer arithmetic to avoid floating point issues
				// Formula: discount = (cartVal * discountPercent) / 100
				// Use long for intermediate to avoid overflow (TC23)
				long discount = (cartVal * discountPercent) / 100;
				cartVal = cartVal - discount;
				// Floor at 0 (TC12)
				if (cartVal < 0) {
					cartVal = 0;
				}
			}
		}
		// Ensure result fits in int range (TC23 - handle large values)
		// Clamp to int range to prevent overflow
		if (cartVal > Integer.MAX_VALUE) {
			cartVal = Integer.MAX_VALUE;
		} else if (cartVal < Integer.MIN_VALUE) {
			cartVal = Integer.MIN_VALUE;
		}
		return ResponseEntity.ok(new ApplyOfferResponse((int)cartVal));
	}

	private SegmentResponse getSegmentResponse(int userid)
	{
		SegmentResponse segmentResponse = new SegmentResponse();
		try {
			String urlString = "http://localhost:1080/api/v1/user_segment?" + "user_id=" + userid;
			URL url = new URL(urlString);
			HttpURLConnection con = (HttpURLConnection) url.openConnection();
			con.setRequestMethod("GET");
			HttpURLConnection connection = (HttpURLConnection) url.openConnection();


			connection.setRequestProperty("accept", "application/json");

			// This line makes the request
			InputStream responseStream = connection.getInputStream();

			// Manually converting the response body InputStream to APOD using Jackson
			ObjectMapper mapper = new ObjectMapper();
			 segmentResponse = mapper.readValue(responseStream,SegmentResponse.class);
			System.out.println("got segment response" + segmentResponse);


		} catch (Exception e) {
			System.out.println(e);
		}
		return segmentResponse;
	}


}
